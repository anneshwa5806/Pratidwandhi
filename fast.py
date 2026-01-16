"""
Real-time Exercise Evaluation API with WebSocket Support
FastAPI implementation of test.py for real-time webcam exercise analysis
"""

import cv2
import numpy as np
import base64
import json
import time
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query, UploadFile, File, Form
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from utils import PoseCalibrator
from metrics import PerformanceMetrics
from ai import analyze_exercise_metrics
from diet_ai import diet_assistant


# Store active sessions
active_sessions: Dict[str, "ExerciseSession"] = {}


class ExerciseSession:
    """Session class to maintain state for each exercise evaluation session."""
    
    VALID_EXERCISES = ['pushup', 'squat', 'situp', 'sitnreach', 'skipping', 
                       'jumpingjacks', 'vjump', 'bjump']
    
    def __init__(self, session_id: str, user_height_cm: float = 170):
        self.session_id = session_id
        self.calibrator = PoseCalibrator(model_path='yolo11n-pose.pt')
        self.metrics = PerformanceMetrics()
        
        # User height calibration
        self.user_height_cm = user_height_cm
        self.cm_per_pixel = None
        self.calibration_frames = []
        self.calibration_complete = False
        self.calibration_frame_count = 30
        
        # Exercise state
        self.current_exercise = None
        self.counter = 0
        self.stage = "up"
        self.feedback = "Setup"
        self.start_time = None
        self.is_active = True
        
        # Smoothing buffers
        self.last_knee_angles = []
        self.last_elbow_angles = []
        
        # Thresholds
        self.thresholds = {
            'pushup': {'down': 90, 'up': 140, 'form_hip_min': 130},
            'squat': {'down': 135, 'up': 155, 'deep': 90},
            'situp': {'up': 70, 'down': 20, 'good_crunch': 50},
            'sitnreach': {'excellent_hip': 60, 'average_hip': 80, 'knee_valid': 165},
            'skipping': {'jump_threshold': 30, 'min_height': 20},
            'jumpingjacks': {'arm_open': 150, 'leg_open': 150},
            'vjump': {'min_height': 30, 'good_countermovement': 110},
            'bjump': {'min_distance': 50, 'good_countermovement': 110}
        }
    
    def _smooth_knee_angle(self, knee_angle):
        """Simple 3-frame moving average for knee angle."""
        if knee_angle is None:
            return None
        self.last_knee_angles.append(knee_angle)
        if len(self.last_knee_angles) > 3:
            self.last_knee_angles.pop(0)
        return int(np.mean(self.last_knee_angles))
    
    def _smooth_elbow_angle(self, elbow_angle):
        """Simple 3-frame moving average for elbow angle."""
        if elbow_angle is None:
            return None
        self.last_elbow_angles.append(elbow_angle)
        if len(self.last_elbow_angles) > 3:
            self.last_elbow_angles.pop(0)
        return int(np.mean(self.last_elbow_angles))
    
    def _calibrate_height(self, keypoints):
        """Calibrate pixel-to-cm ratio using detected person height."""
        if keypoints is None or len(keypoints) < 17:
            return
        
        head = keypoints[0]
        left_ankle = keypoints[15]
        right_ankle = keypoints[16]
        
        min_conf = 0.3
        if head[2] < min_conf:
            return
        
        if left_ankle[2] > right_ankle[2] and left_ankle[2] > min_conf:
            ankle = left_ankle
        elif right_ankle[2] > min_conf:
            ankle = right_ankle
        else:
            return
        
        H_p = np.sqrt((head[0] - ankle[0])**2 + (head[1] - ankle[1])**2)
        
        if H_p < 100:
            return
        
        self.calibration_frames.append(H_p)
        
        if len(self.calibration_frames) >= self.calibration_frame_count:
            avg_H_p = np.mean(self.calibration_frames)
            self.cm_per_pixel = self.user_height_cm / avg_H_p
            self.calibration_complete = True
            self.metrics.cm_per_pixel = self.cm_per_pixel
            self.metrics.user_height_cm = self.user_height_cm
    
    def process_frame(self, frame: np.ndarray) -> Dict[str, Any]:
        """Process a single frame and return results."""
        if not self.is_active or self.current_exercise is None:
            return {"error": "Session not active or no exercise set"}
        
        # Process frame with pose detection
        processed_frame, keypoints, angles = self.calibrator.process_frame(
            frame, show_angles_panel=False
        )
        
        # Run calibration if not complete
        calibration_progress = 0
        if not self.calibration_complete and keypoints is not None:
            self._calibrate_height(keypoints)
            calibration_progress = len(self.calibration_frames) / self.calibration_frame_count * 100
        
        # Process exercise-specific logic
        if keypoints is not None:
            processor = getattr(self, f'process_{self.current_exercise}', None)
            if processor:
                processor(angles, keypoints)
        
        # Build response
        response = {
            "session_id": self.session_id,
            "exercise": self.current_exercise,
            "counter": self.counter,
            "stage": self.stage,
            "feedback": self.feedback,
            "calibration_complete": self.calibration_complete,
            "calibration_progress": calibration_progress,
            "cm_per_pixel": self.cm_per_pixel,
            "timestamp": time.time()
        }
        
        # Add exercise-specific data
        response.update(self._get_exercise_specific_data())
        
        # Resize frame to 320x240 before encoding (faster transfer)
        small_frame = cv2.resize(processed_frame, (320, 240), interpolation=cv2.INTER_NEAREST)
        _, buffer = cv2.imencode('.jpg', small_frame, [cv2.IMWRITE_JPEG_QUALITY, 40])
        response["frame"] = base64.b64encode(buffer).decode('utf-8')
        
        return response
    
    def _get_exercise_specific_data(self) -> Dict[str, Any]:
        """Get exercise-specific metrics data."""
        data = {}
        
        if self.current_exercise == 'sitnreach':
            max_reach = self.metrics.max_reach_distance
            current_reach = self.metrics.reach_distances[-1] if self.metrics.reach_distances else 0
            if self.cm_per_pixel:
                data["max_reach_cm"] = int(max_reach * self.cm_per_pixel)
                data["current_reach_cm"] = int(current_reach * self.cm_per_pixel)
            else:
                data["max_reach_px"] = int(max_reach)
                data["current_reach_px"] = int(current_reach)
        
        elif self.current_exercise == 'skipping':
            data["jump_count"] = self.metrics.jump_count
            data["frequency"] = self.metrics._get_skipping_frequency() if hasattr(self.metrics, '_get_skipping_frequency') else 0
            data["jump_state"] = self.metrics.jump_state
        
        elif self.current_exercise == 'jumpingjacks':
            data["rep_count"] = self.metrics.jj_rep_count
            data["state"] = self.metrics.jj_state
        
        elif self.current_exercise == 'vjump':
            max_height = max(self.metrics.vjump_jump_heights) if self.metrics.vjump_jump_heights else 0
            if self.cm_per_pixel:
                data["max_height_cm"] = int(max_height * self.cm_per_pixel)
            else:
                data["max_height_px"] = int(max_height)
            data["jump_count"] = self.metrics.vjump_jump_count
            data["state"] = self.metrics.vjump_state
        
        elif self.current_exercise == 'bjump':
            max_dist = self.metrics.bjump_max_distance
            if self.cm_per_pixel:
                data["max_distance_cm"] = int(max_dist * self.cm_per_pixel)
            else:
                data["max_distance_px"] = int(max_dist)
            data["jump_count"] = self.metrics.bjump_jump_count
            data["state"] = self.metrics.bjump_state
        
        return data
    
    # =========================================================================
    # Exercise Processing Methods (from test.py)
    # =========================================================================
    
    def process_pushup(self, angles, keypoints):
        """Logic for Pushups."""
        if keypoints is None or len(keypoints) < 17:
            self.feedback = "Body not detected"
            return
        
        left_elbow = angles.get('left_elbow')
        right_elbow = angles.get('right_elbow')
        left_hip = angles.get('left_hip')
        right_hip = angles.get('right_hip')
        
        elbow = None
        hip = None
        
        if left_elbow is not None and left_hip is not None:
            elbow, hip = left_elbow, left_hip
        elif right_elbow is not None and right_hip is not None:
            elbow, hip = right_elbow, right_hip
        elif left_elbow is not None and right_hip is not None:
            elbow, hip = left_elbow, right_hip
        elif right_elbow is not None and left_hip is not None:
            elbow, hip = right_elbow, left_hip
        
        if elbow is None:
            self.feedback = "Position yourself so arms are visible"
            return
        
        elbow = self._smooth_elbow_angle(elbow)
        if elbow is None:
            return
        
        if hip is None:
            hip = 160
        
        # Update metrics
        self.metrics.update_angle_data(
            angles.get('left_elbow'), angles.get('right_elbow'),
            angles.get('left_hip'), angles.get('right_hip'),
            angles.get('left_shoulder'), angles.get('right_shoulder'),
            angles.get('left_knee'), angles.get('right_knee'),
            angles.get('left_ankle'), angles.get('right_ankle'),
            angles.get('left_wrist'), angles.get('right_wrist')
        )
        
        # Form check
        if hip < self.thresholds['pushup']['form_hip_min'] - 20:
            self.feedback = "Fix Back!"
        else:
            self.feedback = "Good Form"
        
        if self.stage is None or self.stage == "":
            self.stage = "UP" if elbow > 140 else "DOWN"
        
        if elbow > self.thresholds['pushup']['up']:
            if self.stage == "DOWN":
                self.counter += 1
                is_good = (self.feedback == "Good Form")
                self.metrics.record_rep(
                    rep_max=self.thresholds['pushup']['up'],
                    rep_min=elbow,
                    duration_seconds=1.0,
                    is_good_form=is_good
                )
            self.stage = "UP"
        elif elbow < self.thresholds['pushup']['down']:
            self.stage = "DOWN"
    
    def process_squat(self, angles, keypoints):
        """Logic for Squats."""
        if keypoints is None or len(keypoints) < 17:
            self.feedback = "Body not detected"
            return
        
        left_knee = angles.get('left_knee')
        right_knee = angles.get('right_knee')
        
        knee = left_knee if left_knee is not None else right_knee
        if knee is None:
            self.feedback = "Move back - show full body"
            return
        
        knee = self._smooth_knee_angle(knee)
        if knee is None:
            return
        
        current_time = time.time()
        torso_angle = angles.get('torso_angle')
        shin_angle = angles.get('shin_angle_left') or angles.get('shin_angle_right')
        
        self.metrics.update_squat_data(keypoints, angles, torso_angle, shin_angle, current_time)
        
        if knee > self.thresholds['squat']['up']:
            if self.stage == "DOWN":
                if self.metrics.rep_bottom_time is not None:
                    concentric_time = current_time - self.metrics.rep_bottom_time
                    self.metrics.concentric_times.append(concentric_time)
                    self.metrics.rep_bottom_time = None
            self.stage = "UP"
            self.metrics.current_phase = 'standing'
        
        elif knee < self.thresholds['squat']['down']:
            self.metrics.current_phase = 'descending'
            if self.stage == "UP" or self.stage == "up":
                self.stage = "DOWN"
                self.counter += 1
                self.metrics.current_phase = 'bottom'
                self.metrics.rep_bottom_time = current_time
                self.metrics.squat_depths.append(knee)
                
                if knee < self.thresholds['squat']['deep']:
                    self.feedback = "Great Depth!"
                    is_good_form = True
                else:
                    self.feedback = "Go Lower"
                    is_good_form = False
                
                self.metrics.record_rep(
                    rep_max=self.thresholds['squat']['up'],
                    rep_min=knee,
                    duration_seconds=1.0,
                    is_good_form=is_good_form
                )
        else:
            if self.stage != "DOWN":
                self.feedback = "Squat"
    
    def process_situp(self, angles, keypoints):
        """Logic for Sit-ups."""
        if keypoints is None or len(keypoints) < 17:
            self.feedback = "Body not detected"
            return
        
        current_time = time.time()
        torso_inclination = angles.get('torso_inclination_horizontal')
        hip_flexion = angles.get('hip_flexion_angle')
        
        if torso_inclination is None:
            self.feedback = "Body not visible"
            return
        
        self.metrics.update_situp_data(keypoints, angles, torso_inclination, hip_flexion, current_time)
        
        if torso_inclination <= self.thresholds['situp']['down']:
            if self.metrics.situp_state == 'descending':
                if self.metrics.situp_peak_time is not None:
                    eccentric_time = current_time - self.metrics.situp_peak_time
                    self.metrics.situp_eccentric_times.append(eccentric_time)
                    self.metrics.situp_peak_time = None
            self.metrics.situp_state = 'rest'
            self.stage = "DOWN"
            if self.metrics.situp_rep_start_time is None:
                self.metrics.situp_rep_start_time = current_time
        
        elif torso_inclination >= self.thresholds['situp']['up'] or \
             (hip_flexion is not None and hip_flexion <= self.thresholds['situp']['good_crunch']):
            if self.metrics.situp_state in ['rest', 'ascending']:
                self.counter += 1
                self.metrics.situp_state = 'peak'
                self.stage = "UP"
                
                if self.metrics.situp_rep_start_time is not None:
                    concentric_time = current_time - self.metrics.situp_rep_start_time
                    self.metrics.situp_concentric_times.append(concentric_time)
                    self.metrics.situp_rep_start_time = None
                
                self.metrics.situp_peak_time = current_time
                self.feedback = "Good Rep!"
                self.metrics.record_rep(
                    rep_max=torso_inclination,
                    rep_min=0,
                    duration_seconds=1.0,
                    is_good_form=True
                )
            
            if torso_inclination < self.thresholds['situp']['up'] - 10:
                self.metrics.situp_state = 'descending'
        else:
            if self.metrics.situp_state == 'rest':
                self.metrics.situp_state = 'ascending'
                self.feedback = "Keep Going Up"
            elif self.metrics.situp_state == 'peak':
                self.metrics.situp_state = 'descending'
                self.feedback = "Controlled Down"
    
    def process_sitnreach(self, angles, keypoints):
        """Logic for Sit-and-Reach."""
        current_time = time.time()
        
        if self.metrics.sitnreach_start_time is None:
            self.metrics.sitnreach_start_time = current_time
        
        self.metrics.sitnreach_test_duration = current_time - self.metrics.sitnreach_start_time
        
        reach_distance = angles.get('reach_distance')
        arm_length = angles.get('arm_length')
        hip_angle = angles.get('sitnreach_hip_angle')
        back_angle = angles.get('sitnreach_back_angle')
        knee_angle = angles.get('sitnreach_knee_angle')
        symmetry_error = angles.get('reach_symmetry')
        
        if reach_distance is None:
            self.feedback = "Position not visible"
            return
        
        self.metrics.update_sitnreach_data(
            keypoints, angles, reach_distance, arm_length,
            hip_angle, back_angle, knee_angle, symmetry_error, current_time
        )
        
        feedback_parts = []
        
        if reach_distance > self.metrics.max_reach_distance * 0.95:
            feedback_parts.append("MAX REACH!")
        elif reach_distance > self.metrics.max_reach_distance * 0.85:
            feedback_parts.append("Keep Reaching")
        else:
            feedback_parts.append("Stretch Forward")
        
        if knee_angle and knee_angle < self.thresholds['sitnreach']['knee_valid']:
            feedback_parts.append("Straighten Legs!")
        
        self.feedback = " | ".join(feedback_parts)
        self.counter = int(self.metrics.max_reach_distance)
    
    def process_skipping(self, angles, keypoints):
        """Logic for Skipping."""
        if keypoints is None or len(keypoints) < 17:
            self.feedback = "Body not detected"
            return
        
        current_time = time.time()
        
        if self.metrics.skip_start_time is None:
            self.metrics.skip_start_time = current_time
        
        self.metrics.update_skipping_data(keypoints, angles, current_time)
        
        feedback_parts = []
        
        if self.metrics.jump_state == 'air':
            self.stage = "AIR"
            feedback_parts.append("IN AIR")
        else:
            self.stage = "GROUND"
            feedback_parts.append("Ready")
        
        self.feedback = " | ".join(feedback_parts)
        self.counter = self.metrics.jump_count
        self.stage = self.metrics.jump_state.upper()
    
    def process_jumpingjacks(self, angles, keypoints):
        """Logic for Jumping Jacks."""
        if keypoints is None or len(keypoints) < 17:
            self.feedback = "Body not detected"
            return
        
        current_time = time.time()
        
        if self.metrics.jj_start_time is None:
            self.metrics.jj_start_time = current_time
        
        self.metrics.update_jumpingjacks_data(keypoints, angles, current_time)
        
        state_text = f"STATE: {self.metrics.jj_state.upper()}"
        self.feedback = state_text
        self.counter = self.metrics.jj_rep_count
        self.stage = self.metrics.jj_state.upper()
    
    def process_vjump(self, angles, keypoints):
        """Logic for Vertical Jump."""
        if keypoints is None or len(keypoints) < 17:
            self.feedback = "Body not detected"
            return
        
        current_time = time.time()
        
        if self.metrics.vjump_start_time is None:
            self.metrics.vjump_start_time = current_time
        
        self.metrics.update_vjump_data(keypoints, angles, current_time)
        
        feedback_parts = []
        state_text = f"STATE: {self.metrics.vjump_state.upper()}"
        feedback_parts.append(state_text)
        
        if self.metrics.vjump_state == 'standing':
            feedback_parts.append("Ready to jump")
        elif self.metrics.vjump_state == 'airborne':
            feedback_parts.append("In the air!")
        elif self.metrics.vjump_state == 'landing':
            feedback_parts.append("Landed!")
            landing_knee = angles.get('vjump_landing_knee_angle')
            if landing_knee:
                if landing_knee < 150:
                    feedback_parts.append(f"Knee too bent ({int(landing_knee)}deg)")
                else:
                    feedback_parts.append(f"Good landing ({int(landing_knee)}deg)")
        
        if self.metrics.vjump_jump_count > 0:
            max_jump = int(max(self.metrics.vjump_jump_heights))
            feedback_parts.append(f"Best: {max_jump}px")
        
        self.feedback = " | ".join(feedback_parts)
        self.counter = self.metrics.vjump_jump_count
        self.stage = self.metrics.vjump_state.upper()
    
    def process_bjump(self, angles, keypoints):
        """Logic for Broad Jump."""
        if keypoints is None or len(keypoints) < 17:
            self.feedback = "Body not detected"
            return
        
        current_time = time.time()
        
        if self.metrics.bjump_start_time is None:
            self.metrics.bjump_start_time = current_time
        
        self.metrics.update_bjump_data(keypoints, angles, current_time)
        
        feedback_parts = []
        state_display = self.metrics.bjump_state.upper()
        feedback_parts.append(state_display)
        
        if self.metrics.bjump_jump_count > 0:
            feedback_parts.append(f"Jumps: {self.metrics.bjump_jump_count}")
            if self.metrics.bjump_max_distance > 0:
                feedback_parts.append(f"Best: {int(self.metrics.bjump_max_distance)}px")
        
        self.feedback = " | ".join(feedback_parts)
        self.counter = self.metrics.bjump_jump_count
        self.stage = self.metrics.bjump_state.upper()
    
    def get_final_metrics(self) -> Dict[str, Any]:
        """Get final metrics for the exercise session."""
        result = None
        
        if self.current_exercise == 'pushup':
            result = self.metrics.pushup_metrics()
        elif self.current_exercise == 'squat':
            result = self.metrics.squat_metrics()
        elif self.current_exercise == 'situp':
            result = self.metrics.situp_metrics()
        elif self.current_exercise == 'sitnreach':
            result = self.metrics.sitnreach_metrics()
        elif self.current_exercise == 'skipping':
            result = self.metrics.skipping_metrics()
        elif self.current_exercise == 'jumpingjacks':
            result = self.metrics.jumpingjacks_metrics()
        elif self.current_exercise == 'vjump':
            result = self.metrics.vjump_metrics()
        elif self.current_exercise == 'bjump':
            result = self.metrics.bjump_metrics()
        
        if result:
            result['timestamp'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            result['session_id'] = self.session_id
        
        return result


# =========================================================================
# FastAPI Application
# =========================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    print("Starting Real-time Exercise API...")
    yield
    print("Shutting down Real-time Exercise API...")
    # Cleanup sessions
    for session in active_sessions.values():
        session.is_active = False
    active_sessions.clear()


app = FastAPI(
    title="Real-time Exercise Evaluation API",
    description="WebSocket-based real-time exercise analysis with pose detection",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Results folder
RESULTS_FOLDER = Path("results")
RESULTS_FOLDER.mkdir(exist_ok=True)


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Real-time Exercise Evaluation API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "exercises": "/exercises",
            "create_session": "/session/create",
            "websocket": "/ws/{session_id}",
            "metrics": "/session/{session_id}/metrics",
            "ai_analysis": "/analyze"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Real-time Exercise Evaluation API",
        "version": "1.0.0",
        "active_sessions": len(active_sessions),
        "timestamp": datetime.now().isoformat()
    }


@app.get("/exercises")
async def list_exercises():
    """List all available exercises."""
    return {
        "exercises": [
            {"id": "pushup", "name": "Push-ups", "description": "Upper body strength exercise"},
            {"id": "squat", "name": "Squats", "description": "Lower body strength exercise"},
            {"id": "situp", "name": "Sit-ups", "description": "Core strength exercise"},
            {"id": "sitnreach", "name": "Sit-and-Reach", "description": "Flexibility test"},
            {"id": "skipping", "name": "Skipping", "description": "Jump rope cardio exercise"},
            {"id": "jumpingjacks", "name": "Jumping Jacks", "description": "Full body cardio exercise"},
            {"id": "vjump", "name": "Vertical Jump", "description": "Explosive power test"},
            {"id": "bjump", "name": "Broad Jump", "description": "Horizontal jump distance test"}
        ]
    }


@app.post("/session/create")
async def create_session(
    exercise: str = Query(..., description="Exercise type"),
    height_cm: float = Query(170, description="User height in centimeters")
):
    """Create a new exercise session."""
    if exercise not in ExerciseSession.VALID_EXERCISES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid exercise. Valid options: {ExerciseSession.VALID_EXERCISES}"
        )
    
    if height_cm < 50 or height_cm > 300:
        raise HTTPException(
            status_code=400,
            detail="Height must be between 50 and 300 cm"
        )
    
    # Generate session ID
    session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{len(active_sessions)}"
    
    # Create session
    session = ExerciseSession(session_id=session_id, user_height_cm=height_cm)
    session.current_exercise = exercise
    session.metrics.exercise = exercise
    session.start_time = time.time()
    
    active_sessions[session_id] = session
    
    return {
        "session_id": session_id,
        "exercise": exercise,
        "height_cm": height_cm,
        "websocket_url": f"/ws/{session_id}",
        "message": "Session created. Connect to WebSocket to start streaming."
    }


@app.get("/session/{session_id}")
async def get_session_info(session_id: str):
    """Get session information."""
    if session_id not in active_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = active_sessions[session_id]
    return {
        "session_id": session_id,
        "exercise": session.current_exercise,
        "counter": session.counter,
        "stage": session.stage,
        "calibration_complete": session.calibration_complete,
        "is_active": session.is_active
    }


@app.get("/session/{session_id}/metrics")
async def get_session_metrics(session_id: str):
    """Get final metrics for a session."""
    if session_id not in active_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = active_sessions[session_id]
    metrics = session.get_final_metrics()
    
    if metrics:
        # Save to file
        result_file = RESULTS_FOLDER / f"metrics_{session_id}.json"
        with open(result_file, 'w') as f:
            json.dump(metrics, f, indent=2, default=lambda o: float(o) if isinstance(o, np.floating) else o)
        
        return {
            "session_id": session_id,
            "metrics": metrics,
            "saved_to": str(result_file)
        }
    
    return {"session_id": session_id, "metrics": None, "message": "No metrics available"}


@app.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """Delete/end a session."""
    if session_id not in active_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = active_sessions[session_id]
    session.is_active = False
    
    # Get final metrics before deletion
    metrics = session.get_final_metrics()
    
    del active_sessions[session_id]
    
    return {
        "message": f"Session {session_id} deleted",
        "final_metrics": metrics
    }


@app.post("/analyze")
async def run_ai_analysis():
    """Run AI analysis on collected metrics."""
    try:
        analysis = analyze_exercise_metrics()
        return {
            "status": "success",
            "analysis": analysis,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")



@app.get("/dashboard/stats")
async def get_dashboard_stats():
    """Get aggregated dashboard stats from saved results."""
    try:
        if not RESULTS_FOLDER.exists():
            return {"stats": [], "chart_data": []}
            
        files = list(RESULTS_FOLDER.glob("metrics_*.json"))
        sessions = []
        
        for file in files:
            try:
                with open(file, 'r') as f:
                    data = json.load(f)
                    sessions.append(data)
            except Exception as e:
                print(f"Error reading {file}: {e}")
                
        # Sort by timestamp
        sessions.sort(key=lambda x: x.get('timestamp', '0'), reverse=True)
        
        # Calculate Aggregates
        total_workouts = len(sessions)
        
        # Recent Score (from last session)
        recent_score = 0
        recent_trend = 0
        if sessions:
            recent_score = sessions[0].get('overall_score', 0)
            if len(sessions) > 1:
                prev_score = sessions[1].get('overall_score', 0)
                recent_trend = recent_score - prev_score
        
        # Chart Data (Last 7 sessions)
        chart_data = []
        for session in reversed(sessions[:7]):
            ts = session.get('timestamp', '')
            try:
                # Assuming timestamp format "YYYY-MM-DD HH:MM:SS"
                date_obj = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
                day_name = date_obj.strftime("%a")
            except:
                day_name = 'Day'
            
            chart_data.append({
                "day": day_name,
                "score": session.get('overall_score', 0)
            })
            
        return {
            "recent_score": recent_score,
            "recent_trend": recent_trend,
            "total_workouts": total_workouts,
            "chart_data": chart_data
        }
            
    except Exception as e:
        print(f"Error generating stats: {e}")
        return {"error": str(e)}



import traceback

@app.post("/diet/chat")
async def diet_chat(
    user_id: str = Form(...),
    message: str = Form(...),
    file: Optional[UploadFile] = File(None)
):
    """Chat with the AI Dietitian, optionally analyzing a PDF report."""
    try:
        pdf_content = None
        if file:
            if file.content_type != "application/pdf":
                raise HTTPException(status_code=400, detail="Only PDF files are supported.")
            pdf_content = await file.read()
        
        response = diet_assistant.get_chat_response(user_id, message, pdf_content)
        
        return {"response": response}
    except Exception as e:
        print(f"Error in diet chat: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# =========================================================================
# WebSocket Endpoint for Real-time Streaming
# =========================================================================

@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint for real-time exercise evaluation.
    
    Client should send:
    - Binary: Raw frame data (JPEG encoded)
    - JSON: {"type": "frame", "data": "<base64_encoded_frame>"}
    - JSON: {"type": "stop"} to end session
    
    Server responds with:
    - JSON with processing results for each frame
    """
    await websocket.accept()
    
    if session_id not in active_sessions:
        await websocket.send_json({"error": "Session not found. Create a session first."})
        await websocket.close()
        return
    
    session = active_sessions[session_id]
    
    # Re-activate session for reconnection
    session.is_active = True
    
    try:
        await websocket.send_json({
            "type": "connected",
            "session_id": session_id,
            "exercise": session.current_exercise,
            "message": "Connected. Start sending frames."
        })
        
        while session.is_active:
            try:
                # Receive data (can be binary or text)
                data = await asyncio.wait_for(websocket.receive(), timeout=30.0)
                
                if "bytes" in data:
                    # Binary frame data
                    frame_bytes = data["bytes"]
                    nparr = np.frombuffer(frame_bytes, np.uint8)
                    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                elif "text" in data:
                    # JSON message
                    message = json.loads(data["text"])
                    
                    if message.get("type") == "stop":
                        break
                    
                    if message.get("type") == "frame":
                        # Base64 encoded frame
                        frame_b64 = message.get("data", "")
                        frame_bytes = base64.b64decode(frame_b64)
                        nparr = np.frombuffer(frame_bytes, np.uint8)
                        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                    else:
                        continue
                else:
                    continue
                
                if frame is None:
                    await websocket.send_json({"error": "Invalid frame data"})
                    continue
                
                # Process frame
                result = session.process_frame(frame)
                
                # Send result
                await websocket.send_json(result)
                
            except asyncio.TimeoutError:
                # Send keepalive
                await websocket.send_json({"type": "keepalive", "timestamp": time.time()})
            
    except WebSocketDisconnect:
        print(f"WebSocket disconnected: {session_id}")
    except Exception as e:
        print(f"WebSocket error: {e}")
        await websocket.send_json({"error": str(e)})
    finally:
        # Mark session as inactive but don't delete (allow metrics retrieval)
        session.is_active = False
        await websocket.close()


# =========================================================================
# WebSocket with Server-side Webcam (for testing)
# =========================================================================

@app.websocket("/ws/webcam/{session_id}")
async def websocket_webcam_endpoint(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint that captures from server-side webcam.
    Useful for testing without client-side camera setup.
    
    Client receives processed frames and metrics.
    Client can send: {"type": "stop"} to end.
    """
    await websocket.accept()
    
    if session_id not in active_sessions:
        await websocket.send_json({"error": "Session not found. Create a session first."})
        await websocket.close()
        return
    
    session = active_sessions[session_id]
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        await websocket.send_json({"error": "Could not open webcam"})
        await websocket.close()
        return
    
    try:
        await websocket.send_json({
            "type": "connected",
            "session_id": session_id,
            "exercise": session.current_exercise,
            "message": "Webcam connected. Streaming frames."
        })
        
        while session.is_active:
            ret, frame = cap.read()
            if not ret:
                await websocket.send_json({"error": "Failed to capture frame"})
                break
            
            # Process frame
            result = session.process_frame(frame)
            
            # Send result
            await websocket.send_json(result)
            
            # Check for stop command (non-blocking)
            try:
                data = await asyncio.wait_for(websocket.receive(), timeout=0.01)
                if "text" in data:
                    message = json.loads(data["text"])
                    if message.get("type") == "stop":
                        break
            except asyncio.TimeoutError:
                pass
            
            # Control frame rate (~30 FPS)
            await asyncio.sleep(0.033)
            
    except WebSocketDisconnect:
        print(f"WebSocket disconnected: {session_id}")
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        cap.release()
        session.is_active = False
        await websocket.close()


# =========================================================================
# HTML Test Page
# =========================================================================

@app.get("/test", response_class=HTMLResponse)
async def test_page():
    """Simple HTML page for testing the WebSocket connection."""
    return """
<!DOCTYPE html>
<html>
<head>
    <title>Exercise API Test</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background: #1a1a2e; color: #eee; }
        .container { max-width: 1200px; margin: 0 auto; }
        h1 { color: #00d4ff; }
        .section { background: #16213e; padding: 20px; margin: 10px 0; border-radius: 10px; }
        button { background: #00d4ff; color: #000; padding: 10px 20px; border: none; 
                 border-radius: 5px; cursor: pointer; margin: 5px; font-size: 14px; }
        button:hover { background: #00a8cc; }
        button:disabled { background: #666; cursor: not-allowed; }
        select, input { padding: 10px; margin: 5px; border-radius: 5px; border: none; }
        #video { width: 640px; height: 480px; background: #000; border-radius: 10px; }
        #output { width: 640px; height: 480px; border-radius: 10px; }
        .stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-top: 20px; }
        .stat-box { background: #0f3460; padding: 15px; border-radius: 8px; text-align: center; }
        .stat-value { font-size: 32px; font-weight: bold; color: #00d4ff; }
        .stat-label { font-size: 12px; color: #aaa; }
        #feedback { font-size: 18px; padding: 15px; background: #0f3460; border-radius: 8px; margin-top: 10px; }
        #log { height: 150px; overflow-y: auto; background: #0a0a15; padding: 10px; 
               font-family: monospace; font-size: 12px; border-radius: 5px; }
        .flex { display: flex; gap: 20px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🏋️ Real-time Exercise Evaluation API Test</h1>
        
        <div class="section">
            <h3>1. Create Session</h3>
            <select id="exercise">
                <option value="pushup">Push-ups</option>
                <option value="squat">Squats</option>
                <option value="situp">Sit-ups</option>
                <option value="sitnreach">Sit-and-Reach</option>
                <option value="skipping">Skipping</option>
                <option value="jumpingjacks">Jumping Jacks</option>
                <option value="vjump">Vertical Jump</option>
                <option value="bjump">Broad Jump</option>
            </select>
            <input type="number" id="height" value="170" min="50" max="300" placeholder="Height (cm)">
            <button onclick="createSession()">Create Session</button>
            <span id="sessionId" style="margin-left: 20px; color: #00d4ff;"></span>
        </div>
        
        <div class="section">
            <h3>2. Start Exercise</h3>
            <button id="startBtn" onclick="startWebcam()" disabled>Start Webcam</button>
            <button id="stopBtn" onclick="stopWebcam()" disabled>Stop</button>
            <button id="metricsBtn" onclick="getMetrics()" disabled>Get Metrics</button>
        </div>
        
        <div class="section">
            <div class="flex">
                <div>
                    <h3>Camera Input</h3>
                    <video id="video" autoplay playsinline></video>
                </div>
                <div>
                    <h3>Processed Output</h3>
                    <img id="output" alt="Processed frame will appear here">
                </div>
            </div>
            
            <div class="stats">
                <div class="stat-box">
                    <div class="stat-value" id="counter">0</div>
                    <div class="stat-label">REPS / COUNT</div>
                </div>
                <div class="stat-box">
                    <div class="stat-value" id="stage">-</div>
                    <div class="stat-label">STAGE</div>
                </div>
                <div class="stat-box">
                    <div class="stat-value" id="calibration">0%</div>
                    <div class="stat-label">CALIBRATION</div>
                </div>
                <div class="stat-box">
                    <div class="stat-value" id="fps">0</div>
                    <div class="stat-label">FPS</div>
                </div>
            </div>
            
            <div id="feedback">Waiting to start...</div>
        </div>
        
        <div class="section">
            <h3>Log</h3>
            <div id="log"></div>
        </div>
    </div>
    
    <script>
        let sessionId = null;
        let ws = null;
        let stream = null;
        let frameCount = 0;
        let lastFpsTime = Date.now();
        
        function log(msg) {
            const logDiv = document.getElementById('log');
            const time = new Date().toLocaleTimeString();
            logDiv.innerHTML = `[${time}] ${msg}<br>` + logDiv.innerHTML;
        }
        
        async function createSession() {
            const exercise = document.getElementById('exercise').value;
            const height = document.getElementById('height').value;
            
            try {
                const response = await fetch(`/session/create?exercise=${exercise}&height_cm=${height}`, {
                    method: 'POST'
                });
                const data = await response.json();
                
                if (data.session_id) {
                    sessionId = data.session_id;
                    document.getElementById('sessionId').textContent = `Session: ${sessionId}`;
                    document.getElementById('startBtn').disabled = false;
                    document.getElementById('metricsBtn').disabled = false;
                    log(`Session created: ${sessionId}`);
                }
            } catch (e) {
                log(`Error: ${e.message}`);
            }
        }
        
        async function startWebcam() {
            if (!sessionId) {
                log('Create a session first!');
                return;
            }
            
            try {
                // Get webcam stream
                stream = await navigator.mediaDevices.getUserMedia({ 
                    video: { width: 640, height: 480 } 
                });
                document.getElementById('video').srcObject = stream;
                
                // Connect WebSocket
                const wsUrl = `ws://${window.location.host}/ws/${sessionId}`;
                ws = new WebSocket(wsUrl);
                
                ws.onopen = () => {
                    log('WebSocket connected');
                    document.getElementById('startBtn').disabled = true;
                    document.getElementById('stopBtn').disabled = false;
                    startStreaming();
                };
                
                ws.onmessage = (event) => {
                    const data = JSON.parse(event.data);
                    
                    if (data.frame) {
                        document.getElementById('output').src = 'data:image/jpeg;base64,' + data.frame;
                    }
                    
                    if (data.counter !== undefined) {
                        document.getElementById('counter').textContent = data.counter;
                    }
                    if (data.stage) {
                        document.getElementById('stage').textContent = data.stage;
                    }
                    if (data.feedback) {
                        document.getElementById('feedback').textContent = data.feedback;
                    }
                    if (data.calibration_progress !== undefined) {
                        const progress = data.calibration_complete ? '100%' : `${Math.round(data.calibration_progress)}%`;
                        document.getElementById('calibration').textContent = progress;
                    }
                    
                    // Calculate FPS
                    frameCount++;
                    const now = Date.now();
                    if (now - lastFpsTime >= 1000) {
                        document.getElementById('fps').textContent = frameCount;
                        frameCount = 0;
                        lastFpsTime = now;
                    }
                };
                
                ws.onclose = () => {
                    log('WebSocket disconnected');
                    stopWebcam();
                };
                
                ws.onerror = (e) => {
                    log(`WebSocket error: ${e}`);
                };
                
            } catch (e) {
                log(`Error: ${e.message}`);
            }
        }
        
        function startStreaming() {
            const video = document.getElementById('video');
            const canvas = document.createElement('canvas');
            canvas.width = 640;
            canvas.height = 480;
            const ctx = canvas.getContext('2d');
            
            function sendFrame() {
                if (!ws || ws.readyState !== WebSocket.OPEN) return;
                
                ctx.drawImage(video, 0, 0, 640, 480);
                canvas.toBlob((blob) => {
                    if (ws && ws.readyState === WebSocket.OPEN) {
                        ws.send(blob);
                    }
                }, 'image/jpeg', 0.8);
                
                requestAnimationFrame(sendFrame);
            }
            
            sendFrame();
        }
        
        function stopWebcam() {
            if (ws) {
                ws.send(JSON.stringify({type: 'stop'}));
                ws.close();
                ws = null;
            }
            
            if (stream) {
                stream.getTracks().forEach(track => track.stop());
                stream = null;
            }
            
            document.getElementById('startBtn').disabled = false;
            document.getElementById('stopBtn').disabled = true;
            log('Stopped');
        }
        
        async function getMetrics() {
            if (!sessionId) {
                log('No session!');
                return;
            }
            
            try {
                const response = await fetch(`/session/${sessionId}/metrics`);
                const data = await response.json();
                log('Metrics: ' + JSON.stringify(data.metrics, null, 2));
                console.log('Metrics:', data.metrics);
            } catch (e) {
                log(`Error: ${e.message}`);
            }
        }
    </script>
</body>
</html>
"""


# =========================================================================
# Run Server
# =========================================================================

if __name__ == "__main__":
    print("\n" + "="*60)
    print("  Real-time Exercise Evaluation API")
    print("="*60)
    print("\nEndpoints:")
    print("  - API Docs: http://localhost:8000/docs")
    print("  - Test Page: http://localhost:8000/test")
    print("  - Health: http://localhost:8000/health")
    print("\nWebSocket Usage:")
    print("  1. POST /session/create?exercise=vjump&height_cm=170")
    print("  2. Connect to ws://localhost:8000/ws/{session_id}")
    print("  3. Send frames as binary JPEG or base64 JSON")
    print("  4. Receive real-time analysis results")
    print("="*60 + "\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)
