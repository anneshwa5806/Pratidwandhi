
import cv2
import asyncio
import websockets
import numpy as np
import time

# Configuration
SERVER_URL = "ws://localhost:8000/ws/situp" # Default to situp
CAMERA_ID = 0

async def run_client():
    cap = cv2.VideoCapture(CAMERA_ID)
    if not cap.isOpened():
        print("Cannot open camera")
        return

    print(f"Connecting to {SERVER_URL}...")
    async with websockets.connect(SERVER_URL) as websocket:
        print("Connected! Press 'q' to quit.")
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                start_time = time.time()
                
                # Encode frame to JPEG
                _, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
                
                # Send frame
                await websocket.send(buffer.tobytes())
                
                # Receive processed frame
                response = await websocket.recv()
                
                # Decode response
                nparr = np.frombuffer(response, np.uint8)
                processed_frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                # Calculate FPS
                latency = (time.time() - start_time) * 1000
                fps = 1.0 / (time.time() - start_time)
                
                cv2.putText(processed_frame, f"Latency: {latency:.1f}ms ({fps:.1f} FPS)", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                
                cv2.imshow("Client View (Processed by Server)", processed_frame)
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
                    
        except websockets.exceptions.ConnectionClosed:
            print("Connection closed by server")
        except Exception as e:
            print(f"Error: {e}")
        finally:
            cap.release()
            cv2.destroyAllWindows()

if __name__ == "__main__":
    try:
        asyncio.run(run_client())
    except KeyboardInterrupt:
        pass
