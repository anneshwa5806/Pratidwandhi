'use client';

import { useEffect, useRef, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { useExerciseSocket } from '@/hooks/useExerciseSocket';
import { getSessionInfo, getSessionMetrics, EXERCISES } from '@/lib/api';
import jsPDF from 'jspdf';
import { Download, Share2, Home } from 'lucide-react';
import styles from './session.module.css';

export default function SessionPage() {
  const params = useParams();
  const router = useRouter();
  const sessionId = params.id;

  const videoRef = useRef(null);
  const [sessionInfo, setSessionInfo] = useState(null);
  const [isEnded, setIsEnded] = useState(false);
  const [finalMetrics, setFinalMetrics] = useState(null);

  const {
    isConnected,
    isStreaming,
    metrics,
    error,
    connect,
    disconnect,
    startStreaming,
    stopStreaming,
  } = useExerciseSocket(sessionId);

  // Get session info and exercise details
  useEffect(() => {
    getSessionInfo(sessionId)
      .then(info => {
        setSessionInfo(info);
      })
      .catch(err => {
        console.error('Failed to get session info:', err);
      });
  }, [sessionId]);

  const exerciseInfo = sessionInfo
    ? EXERCISES.find(e => e.id === sessionInfo.exercise)
    : null;

  // Handle start
  const handleStart = async () => {
    if (!isConnected) {
      connect();
    }
  };

  // Start streaming when connected
  useEffect(() => {
    if (isConnected && !isStreaming && videoRef.current) {
      startStreaming(videoRef.current);
    }
  }, [isConnected, isStreaming, startStreaming]);

  // Handle stop
  const handleStop = async () => {
    stopStreaming();
    disconnect();
    setIsEnded(true);

    try {
      const result = await getSessionMetrics(sessionId);
      setFinalMetrics(result.metrics);
    } catch (e) {
      console.error('Failed to get metrics:', e);
    }
  };

  // Back to home
  const handleBack = () => {
    disconnect();
    router.push('/');
  };




  // ... (existing helper function)

  // Download PDF Report
  const downloadPDF = () => {
    if (!finalMetrics) return;

    const doc = new jsPDF();
    const pageWidth = doc.internal.pageSize.getWidth();

    // Header
    doc.setFillColor(15, 23, 42); // Dark blue background
    doc.rect(0, 0, pageWidth, 40, 'F');

    doc.setTextColor(255, 255, 255);
    doc.setFontSize(22);
    doc.setFont('helvetica', 'bold');
    doc.text('Pratidwandhi', 20, 20);

    doc.setFontSize(12);
    doc.setFont('helvetica', 'normal');
    doc.text('Session Report', 20, 30);

    const date = new Date().toLocaleDateString() + ' ' + new Date().toLocaleTimeString();
    doc.text(date, pageWidth - 20, 30, { align: 'right' });

    // Session Summary
    let y = 60;
    doc.setTextColor(15, 23, 42);
    doc.setFontSize(16);
    doc.setFont('helvetica', 'bold');
    doc.text('Performance Summary', 20, y);

    y += 15;
    doc.setFontSize(12);
    doc.setFont('helvetica', 'normal');

    // Grid layout for basic stats
    const stats = [
      { label: 'Exercise', value: finalMetrics.exercise || 'N/A' },
      { label: 'Overall Score', value: finalMetrics.overall_score || '0' },
      { label: 'Total Reps', value: finalMetrics.repetitions?.total || '0' },
      { label: 'Rating', value: finalMetrics.rating || 'N/A' },
    ];

    stats.forEach((stat, i) => {
      doc.setTextColor(100, 116, 139); // Gray label
      doc.text(stat.label, 20, y + (i * 10));
      doc.setTextColor(15, 23, 42); // Dark value
      doc.setFont('helvetica', 'bold');
      doc.text(String(stat.value), 70, y + (i * 10));
      doc.setFont('helvetica', 'normal');
    });

    // Form Analysis
    y += 60;
    doc.setFontSize(16);
    doc.setFont('helvetica', 'bold');
    doc.text('Form Analysis', 20, y);
    y += 15;

    const scores = finalMetrics.scores || {};
    const formStats = [
      { label: 'Form Accuracy', value: scores.form ? `${scores.form}%` : 'N/A' },
      { label: 'Range of Motion', value: scores.rom ? `${scores.rom}%` : 'N/A' },
      { label: 'Body Alignment', value: scores.alignment ? `${scores.alignment}%` : 'N/A' },
    ];

    doc.setFontSize(12);
    doc.setFont('helvetica', 'normal');
    formStats.forEach((stat, i) => {
      doc.setTextColor(100, 116, 139);
      doc.text(stat.label, 20, y + (i * 10));
      doc.setTextColor(15, 23, 42);
      doc.setFont('helvetica', 'bold');
      doc.text(String(stat.value), 70, y + (i * 10));
      doc.setFont('helvetica', 'normal');
    });

    y += 50;

    // Rep Breakdown
    if (finalMetrics.repetitions) {
      doc.setFillColor(241, 245, 249);
      doc.roundedRect(20, y, 170, 30, 3, 3, 'F');

      doc.setTextColor(15, 23, 42);
      doc.setFontSize(14);
      doc.text('Repetition Quality', 30, y + 20);

      doc.setTextColor(34, 197, 94); // Green
      doc.text(`Good: ${finalMetrics.repetitions.good}`, 100, y + 20);

      doc.setTextColor(239, 68, 68); // Red
      doc.text(`Needs Imp: ${finalMetrics.repetitions.bad}`, 150, y + 20);
    }

    // Save
    doc.save(`Pratidwandhi_Session_${sessionId}.pdf`);
  };

  return (
    <main className={styles.main}>
      {/* Header (same as before) */}
      <header className={styles.header}>
        <button className={styles.backBtn} onClick={handleBack}>
          ← Back
        </button>
        <div className={styles.sessionInfo}>
          {exerciseInfo && (
            <>
              <span className={styles.exerciseIcon}>{exerciseInfo.icon}</span>
              <span className={styles.exerciseName}>{exerciseInfo.name}</span>
            </>
          )}
        </div>
        <div className={styles.connectionStatus}>
          <span className={`${styles.statusDot} ${isConnected ? styles.connected : ''}`}></span>
          {isConnected ? 'Connected' : 'Disconnected'}
        </div>
      </header>

      {/* Main Content */}
      <div className={styles.content}>
        {/* Video Section (same as before) */}
        <div className={styles.videoSection}>
          <div className={styles.videoContainer}>
            {/* Local video */}
            <video
              ref={videoRef}
              className={styles.videoHidden}
              autoPlay
              playsInline
              muted
            />

            {/* Processed Frame */}
            {metrics.frameData ? (
              <img
                src={`data:image/jpeg;base64,${metrics.frameData}`}
                alt="Processed frame"
                className={styles.processedFrame}
              />
            ) : (
              <div className={styles.videoPlaceholder}>
                {!isConnected && !isEnded && (
                  <div className={styles.placeholderContent}>
                    <span className={styles.cameraIcon}>📹</span>
                    <p>Click Start to enable camera</p>
                  </div>
                )}
                {isConnected && !isStreaming && (
                  <div className={styles.placeholderContent}>
                    <span className={styles.spinner}></span>
                    <p>Initializing camera...</p>
                  </div>
                )}
              </div>
            )}

            {/* Overlay Stats */}
            {isStreaming && (
              <div className={styles.overlayStats}>
                <span className={styles.fpsCounter}>{metrics.fps} FPS</span>
                {!metrics.calibrationComplete && (
                  <span className={styles.calibrating}>
                    Calibrating... {Math.round(metrics.calibrationProgress)}%
                  </span>
                )}
              </div>
            )}
          </div>

          {/* Controls */}
          <div className={styles.controls}>
            {!isEnded ? (
              <>
                {!isConnected ? (
                  <button className="btn-primary" onClick={handleStart}>
                    🎬 Start Exercise
                  </button>
                ) : (
                  <button className="btn-secondary" onClick={handleStop}>
                    ⏹️ Stop & Get Results
                  </button>
                )}
              </>
            ) : (
              <div style={{ display: 'flex', gap: '16px' }}>
                <button className="btn-secondary" onClick={downloadPDF} style={{ gap: '8px' }}>
                  <Download size={18} /> Download Report
                </button>
                <button className="btn-primary" onClick={handleBack} style={{ gap: '8px' }}>
                  <Home size={18} /> Back Home
                </button>
              </div>
            )}
          </div>
        </div>

        {/* Metrics Panel */}
        <div className={styles.metricsPanel}>
          {/* Live Metrics (Show only when NOT ended) */}
          {!isEnded ? (
            <>
              <div className={`${styles.statCard} ${styles.primaryStat}`}>
                <div className={styles.statValue}>{metrics.counter}</div>
                <div className={styles.statLabel}>Reps / Count</div>
              </div>

              <div className={styles.statsGrid}>
                <div className={styles.statCard}>
                  <div className={styles.statValueSmall}>{metrics.stage}</div>
                  <div className={styles.statLabel}>Stage</div>
                </div>

                <div className={styles.statCard}>
                  <div className={styles.statValueSmall}>
                    {metrics.calibrationComplete ? '✓' : `${Math.round(metrics.calibrationProgress)}%`}
                  </div>
                  <div className={styles.statLabel}>Calibration</div>
                </div>
              </div>

              <div className={`${styles.feedbackBanner} ${styles[getFeedbackType(metrics.feedback)]}`}>
                <span className={styles.feedbackText}>{metrics.feedback}</span>
              </div>
            </>
          ) : (
            /* Final Results Card */
            <div className={styles.finalResultsCard}>
              <h3 className={styles.finalTitle}>Session Complete! 🎉</h3>

              {finalMetrics && (
                <div className={styles.resultsGrid}>
                  <div className={styles.resultItem}>
                    <span className={styles.resultLabel}>Total Reps</span>
                    <span className={styles.resultValue}>{finalMetrics.repetitions?.total || 0}</span>
                  </div>
                  <div className={styles.resultItem}>
                    <span className={styles.resultLabel}>Score</span>
                    <span className={styles.resultValue} style={{ color: 'var(--accent-primary)' }}>{finalMetrics.overall_score || 0}</span>
                  </div>
                  <div className={styles.resultItem}>
                    <span className={styles.resultLabel}>Good Reps</span>
                    <span className={styles.resultValue} style={{ color: 'var(--accent-success)' }}>{finalMetrics.repetitions?.good || 0}</span>
                  </div>
                  <div className={styles.resultItem}>
                    <span className={styles.resultLabel}>Poor Form</span>
                    <span className={styles.resultValue} style={{ color: 'var(--accent-danger)' }}>{finalMetrics.repetitions?.bad || 0}</span>
                  </div>
                </div>
              )}

              <div className={styles.ratingBox}>
                <span className={styles.ratingLabel}>AI Rating</span>
                <p className={styles.ratingText}>{finalMetrics?.rating || 'Calculating...'}</p>
              </div>
            </div>
          )}

          {error && (
            <div className={styles.errorBanner}>
              ⚠️ {error}
            </div>
          )}
        </div>
      </div>
    </main>
  );
}

function getFeedbackType(feedback) {
  if (!feedback) return 'neutral';
  const lower = feedback.toLowerCase();
  if (lower.includes('good') || lower.includes('great') || lower.includes('max')) return 'success';
  if (lower.includes('fix') || lower.includes('lower') || lower.includes('straight')) return 'warning';
  return 'neutral';
}
