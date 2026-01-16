'use client';

import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { useRouter } from 'next/navigation';
import {
  Activity,
  Users,
  Utensils,
  GraduationCap,
  ArrowRight,
  TrendingUp,
  Heart,
  Timer
} from 'lucide-react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer
} from 'recharts';
import styles from './page.module.css';

// Mock Data
const PERFORMANCE_DATA = [
  { day: 'Mon', score: 65 },
  { day: 'Tue', score: 72 },
  { day: 'Wed', score: 68 },
  { day: 'Thu', score: 85 },
  { day: 'Fri', score: 82 },
  { day: 'Sat', score: 90 },
  { day: 'Sun', score: 88 },
];


export default function LandingPage() {
  const router = useRouter();
  const [mounted, setMounted] = useState(false);
  const [stats, setStats] = useState({
    recent_score: 0,
    recent_trend: 0,
    total_workouts: 0,
    chart_data: []
  });

  useEffect(() => {
    setMounted(true);
    fetchDashboardStats();
  }, []);

  const fetchDashboardStats = async () => {
    try {
      const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
      const res = await fetch(`${API_URL}/dashboard/stats`);
      if (res.ok) {
        const data = await res.json();
        setStats(data);
      }
    } catch (error) {
      console.error("Failed to fetch dashboard stats:", error);
    }
  };

  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1,
        delayChildren: 0.2
      }
    }
  };

  const itemVariants = {
    hidden: { y: 20, opacity: 0 },
    visible: {
      y: 0,
      opacity: 1,
      transition: { type: "spring", stiffness: 100 }
    }
  };

  return (
    <main className={styles.container}>
      {/* Intro / Hero Section */}
      <motion.section
        className={styles.hero}
        initial="hidden"
        animate="visible"
        variants={containerVariants}
      >
        <div className={styles.heroBackground} />

        <motion.h1 className={styles.titleMain} variants={itemVariants}>
          Elevate Your <span className={styles.highlight}>Potential</span>
          <br /> With Pratidwandhi
        </motion.h1>

        <motion.p className={styles.subtitle} variants={itemVariants}>
          The world's most advanced AI-powered fitness analytics platform.
          Real-time form correction, personalized dietary plans, and a global community of elite athletes.
        </motion.p>

        <motion.button
          className="btn-primary"
          variants={itemVariants}
          onClick={() => document.getElementById('dashboard').scrollIntoView({ behavior: 'smooth' })}
        >
          View Your Progress <ArrowRight size={20} />
        </motion.button>
      </motion.section>

      {/* Dashboard Section */}
      <div id="dashboard" className={styles.dashboard}>
        <motion.div
          initial={{ opacity: 0, y: 40 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.8 }}
        >
          <div className={styles.dashboardHeader}>
            <div>
              <h2 className={styles.sectionTitle}>Your Performance</h2>
              <p className={styles.dateLabel}>Last 7 Sessions • Generalized Score</p>
            </div>
          </div>

          {/* Metrics Grid */}
          <div className={styles.metricsGrid}>
            <MetricCard
              title="Recent Score"
              value={`${stats.recent_score}%`}
              trend={stats.recent_trend >= 0 ? `+${stats.recent_trend}%` : `${stats.recent_trend}%`}
              icon={<Activity size={24} />}
              isUp={stats.recent_trend >= 0}
            />
            <MetricCard
              title="Workouts"
              value={stats.total_workouts}
              trend="+0"
              icon={<TrendingUp size={24} />}
              isUp={true}
            />
            <MetricCard
              title="Avg Heart Rate"
              value="142 bpm"
              trend="-2"
              icon={<Heart size={24} />}
              isUp={true}
            />
            <MetricCard
              title="Active Time"
              value="4h 20m"
              trend="+45m"
              icon={<Timer size={24} />}
              isUp={true}
            />
          </div>

          {/* Chart */}
          <div className={styles.chartSection}>
            <div style={{ width: '100%', height: 300 }}>
              <ResponsiveContainer>
                <LineChart data={stats.chart_data.length > 0 ? stats.chart_data : PERFORMANCE_DATA}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                  <XAxis
                    dataKey="day"
                    stroke="rgba(255,255,255,0.5)"
                    tick={{ fill: 'rgba(255,255,255,0.5)' }}
                  />
                  <YAxis
                    stroke="rgba(255,255,255,0.5)"
                    tick={{ fill: 'rgba(255,255,255,0.5)' }}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'rgba(15, 23, 42, 0.9)',
                      border: '1px solid rgba(255,255,255,0.1)',
                      borderRadius: '8px'
                    }}
                  />
                  <Line
                    type="monotone"
                    dataKey="score"
                    stroke="#00d4ff"
                    strokeWidth={3}
                    dot={{ fill: '#00d4ff', strokeWidth: 2 }}
                    activeDot={{ r: 8 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Action Navigation Grid */}
          <div className={styles.actionGrid}>
            <ActionCard
              title="Take New Test"
              description="Analyze your form with AI-driven tests."
              icon={<Activity size={32} />}
              bgImage="https://images.unsplash.com/photo-1534438327276-14e5300c3a48?q=80&w=1470&auto=format&fit=crop"
              onClick={() => router.push('/tests')}
            />

            <ActionCard
              title="Community"
              description="Join challenges, earn badges, and compete."
              icon={<Users size={32} />}
              bgImage="https://images.unsplash.com/photo-1552674605-4694559e5bc7?q=80&w=1470&auto=format&fit=crop"
              onClick={() => router.push('/community')}
            />

            <ActionCard
              title="Dietary Assistant"
              description="AI-powered meal plans based on your activity."
              icon={<Utensils size={32} />}
              bgImage="https://images.unsplash.com/photo-1490645935967-10de6ba17061?q=80&w=1453&auto=format&fit=crop"
              onClick={() => router.push('/diet')}
            />

            <ActionCard
              title="Mentorship"
              description="Connect with pros and crowdfund your journey."
              icon={<GraduationCap size={32} />}
              bgImage="https://images.unsplash.com/photo-1517245386807-bb43f82c33c4?q=80&w=1470&auto=format&fit=crop"
              onClick={() => router.push('/mentorship')}
            />
          </div>
        </motion.div>
      </div>
    </main>
  );
}

function MetricCard({ title, value, trend, icon, isUp }) {
  return (
    <div className={styles.metricCard}>
      <div className={styles.metricHeader}>
        <div className={styles.metricIcon}>{icon}</div>
        <div className={`${styles.metricTrend} ${isUp ? styles.trendUp : styles.trendDown}`}>
          {trend}
        </div>
      </div>
      <div className={styles.metricValue}>{value}</div>
      <div className={styles.metricLabel}>{title}</div>
    </div>
  );
}

function ActionCard({ title, description, icon, bgImage, onClick }) {
  return (
    <div className={styles.actionCard} onClick={onClick}>
      <img src={bgImage} alt={title} className={styles.cardBg} />
      <div className={styles.iconOverlay}>{icon}</div>
      <div className={styles.cardContent}>
        <h3 className={styles.cardTitle}>{title}</h3>
        <p className={styles.cardDesc}>{description}</p>
      </div>
    </div>
  );
}
