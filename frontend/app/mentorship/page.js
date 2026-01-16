'use client';

import { motion } from 'framer-motion';
import { Target, Users, TrendingUp } from 'lucide-react';
import styles from './mentorship.module.css';

const MENTORS = [
    { id: 1, name: 'David Goggins', focus: 'Mental Toughness', image: 'https://images.unsplash.com/photo-1541534741688-6078c6bfb5c5?q=80&w=1469&auto=format&fit=crop' },
    { id: 2, name: 'Serena W.', focus: 'Peak Performance', image: 'https://images.unsplash.com/photo-1594381898411-846e7d193883?q=80&w=1374&auto=format&fit=crop' }
];

const CAMPAIGNS = [
    { id: 1, title: 'Road to Olympics 2028', raised: 12500, goal: 50000, user: 'Usain Bolt Jr.' },
    { id: 2, title: 'Rehabilitation Fund', raised: 4200, goal: 10000, user: 'Jane Doe' }
];

export default function MentorshipPage() {
    return (
        <main className={styles.main}>
            <header className={styles.header}>
                <h1 className={styles.title}>Mentorship & Support</h1>
                <p className={styles.subtitle}>Connect with world-class mentors and fund your athletic dreams.</p>

                <div className={styles.headerStats}>
                    <StatBox icon={<Users />} value="500+" label="Mentors" />
                    <StatBox icon={<Target />} value="$2M+" label="Funded" />
                    <StatBox icon={<TrendingUp />} value="98%" label="Success Rate" />
                </div>
            </header>

            <section className={styles.section}>
                <div className={styles.sectionHeader}>
                    <h2>Top Mentors</h2>
                    <button className="btn-secondary">View All</button>
                </div>
                <div className={styles.grid}>
                    {MENTORS.map((m, i) => (
                        <motion.div
                            key={m.id}
                            className={styles.card}
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: i * 0.1 }}
                        >
                            <div className={styles.cardImage} style={{ backgroundImage: `url(${m.image})` }}></div>
                            <div className={styles.cardContent}>
                                <h3>{m.name}</h3>
                                <p>{m.focus}</p>
                                <button className="btn-primary" style={{ marginTop: '16px', width: '100%' }}>Connect</button>
                            </div>
                        </motion.div>
                    ))}
                </div>
            </section>

            <section className={styles.section}>
                <div className={styles.sectionHeader}>
                    <h2>Active Crowdfunding Campaigns</h2>
                    <button className="btn-primary">Start Campaign</button>
                </div>
                <div className={styles.list}>
                    {CAMPAIGNS.map((c, i) => (
                        <motion.div
                            key={c.id}
                            className={styles.fundCard}
                            whileHover={{ scale: 1.02 }}
                        >
                            <div className={styles.fundInfo}>
                                <h3>{c.title}</h3>
                                <p>by {c.user}</p>
                            </div>
                            <div className={styles.fundProgress}>
                                <div className={styles.progressBar}>
                                    <div
                                        className={styles.progressFill}
                                        style={{ width: `${(c.raised / c.goal) * 100}%` }}
                                    ></div>
                                </div>
                                <div className={styles.fundStats}>
                                    <span>${c.raised.toLocaleString()} raised</span>
                                    <span>Goal: ${c.goal.toLocaleString()}</span>
                                </div>
                            </div>
                        </motion.div>
                    ))}
                </div>
            </section>
        </main>
    );
}

function StatBox({ icon, value, label }) {
    return (
        <div className={styles.statBox}>
            <div className={styles.statIcon}>{icon}</div>
            <div className={styles.statValue}>{value}</div>
            <div className={styles.statLabel}>{label}</div>
        </div>
    );
}
