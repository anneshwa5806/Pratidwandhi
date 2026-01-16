'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { Heart, MessageCircle, Share2, Award, Zap, MoreHorizontal, Image as ImageIcon, Send } from 'lucide-react';
import styles from './community.module.css';

const MOCK_POSTS = [
    {
        id: 1,
        user: 'Sarah Jenkins',
        role: 'Elite Athlete',
        time: '2 hours ago',
        content: 'Just smashed my personal best on the Form Correction test! The AI feedback on my squat depth was a game changer. Finally hit that 95% accuracy score I\u2019ve been chasing! 🚀🏋️‍♀️ #Pratidwandhi #NewPR #LegDay',
        likes: 124,
        comments: 18,
        image: 'https://images.unsplash.com/photo-1517836357463-d25dfeac3438?q=80&w=1470&auto=format&fit=crop'
    },
    {
        id: 2,
        user: 'Mike Chen',
        role: 'Pro Trainer',
        time: '5 hours ago',
        content: 'Join me for a group session tomorrow at 10 AM EST. We will be focusing on stability and core strength. Earn your "Core Master" badge and let\u2019s crush those goals together! 🏆🔥',
        likes: 89,
        comments: 45,
        image: null
    },
    {
        id: 3,
        user: 'Emma Watson',
        role: 'Yoga Instructor',
        time: '1 day ago',
        content: 'Consistency is key! 🧘‍♀️ 30 days of straight practice and my flexibility score has improved by 40%. Loving the new metrics dashboard.',
        likes: 256,
        comments: 32,
        image: 'https://images.unsplash.com/photo-1599901860904-17e6ed7083a0?q=80&w=1469&auto=format&fit=crop'
    }
];

export default function CommunityPage() {
    return (
        <main className={styles.main}>
            {/* Left Sidebar - Profile */}
            <aside className={styles.sidebar}>
                <div className={styles.profileCard}>
                    <div className={styles.avatar}>AL</div>
                    <h2 className={styles.userName}>Alex Lawson</h2>
                    <p className={styles.userRole}>Premium Member</p>
                    <div className={styles.statsRow}>
                        <div className={styles.statItem}>
                            <span className={styles.statVal}>850</span>
                            <span className={styles.statLbl}>Points</span>
                        </div>
                        <div className={styles.statItem}>
                            <span className={styles.statVal}>12</span>
                            <span className={styles.statLbl}>Badges</span>
                        </div>
                        <div className={styles.statItem}>
                            <span className={styles.statVal}>98%</span>
                            <span className={styles.statLbl}>Rank</span>
                        </div>
                    </div>
                </div>

                <div className={styles.widget}>
                    <h3 className={styles.widgetTitle}>
                        Active Challenges
                        <span style={{ fontSize: '0.75rem', color: 'var(--accent-primary)', cursor: 'pointer' }}>View All</span>
                    </h3>
                    <div className={styles.couponList}>
                        <div className={styles.coupon}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                                <p style={{ fontWeight: 600 }}>7-Day Streak</p>
                                <span style={{ color: 'var(--accent-success)', fontSize: '0.875rem' }}>5/7 Days</span>
                            </div>
                            <div style={{ width: '100%', height: '6px', background: 'rgba(255,255,255,0.1)', borderRadius: '3px', overflow: 'hidden' }}>
                                <div style={{ width: '70%', height: '100%', background: 'linear-gradient(90deg, var(--accent-primary), var(--accent-secondary))' }}></div>
                            </div>
                        </div>
                        <div className={styles.coupon}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                                <p style={{ fontWeight: 600 }}>Marathon Prep</p>
                                <span style={{ color: 'var(--accent-warning)', fontSize: '0.875rem' }}>2/10 km</span>
                            </div>
                            <div style={{ width: '100%', height: '6px', background: 'rgba(255,255,255,0.1)', borderRadius: '3px', overflow: 'hidden' }}>
                                <div style={{ width: '20%', height: '100%', background: 'linear-gradient(90deg, var(--accent-warning), #f59e0b)' }}></div>
                            </div>
                        </div>
                    </div>
                </div>
            </aside>

            {/* Main Feed */}
            <section className={styles.feed}>
                <div className={styles.createPost}>
                    <div className={styles.postAvatar} style={{ background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-secondary))' }}></div>
                    <div style={{ flex: 1, display: 'flex', gap: '8px' }}>
                        <input type="text" placeholder="Share your achievement..." className={styles.postInput} />
                        <button className="btn-primary" style={{ padding: '0 16px', borderRadius: '16px' }}>
                            <Send size={18} />
                        </button>
                    </div>
                </div>

                {MOCK_POSTS.map((post, i) => (
                    <motion.div
                        key={post.id}
                        className={styles.postCard}
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: i * 0.1 }}
                    >
                        <div className={styles.postHeader}>
                            <div className={styles.postUser}>
                                <div className={styles.postAvatar}></div>
                                <div>
                                    <h3 className={styles.userName} style={{ marginBottom: 0 }}>{post.user}</h3>
                                    <p className={styles.userRole} style={{ marginBottom: 0, fontSize: '0.75rem' }}>{post.role} • {post.time}</p>
                                </div>
                            </div>
                            <button style={{ background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}>
                                <MoreHorizontal size={20} />
                            </button>
                        </div>

                        <p className={styles.postContent}>{post.content}</p>

                        {post.image && (
                            <img src={post.image} alt="Post content" className={styles.postImage} />
                        )}

                        <div className={styles.postActions}>
                            <button className={styles.actionBtn}><Heart size={18} /> {post.likes}</button>
                            <button className={styles.actionBtn}><MessageCircle size={18} /> {post.comments}</button>
                            <button className={styles.actionBtn}><Share2 size={18} /> Share</button>
                        </div>
                    </motion.div>
                ))}
            </section>

            {/* Right Panel */}
            <aside className={styles.rightPanel}>
                <div className={styles.widget}>
                    <h3 className={styles.widgetTitle}>Your Badges</h3>
                    <div className={styles.badgeGrid}>
                        <div className={styles.badge} title="Early Adopter">
                            <Award className="text-yellow-400 group-hover:scale-110 transition-transform" />
                            <span style={{ fontSize: '0.6rem', color: 'var(--text-muted)' }}>Pioneer</span>
                        </div>
                        <div className={styles.badge} title="Form Master">
                            <Zap className="text-blue-400" />
                            <span style={{ fontSize: '0.6rem', color: 'var(--text-muted)' }}>Pro</span>
                        </div>
                        <div className={styles.badge} title="Social">
                            <UsersIcon />
                            <span style={{ fontSize: '0.6rem', color: 'var(--text-muted)' }}>Social</span>
                        </div>
                        <div className={styles.badge} style={{ borderStyle: 'dashed', opacity: 0.5 }}>
                            <div style={{ width: 20, height: 20, borderRadius: '50%', background: 'rgba(255,255,255,0.1)' }}></div>
                        </div>
                    </div>
                </div>

                <div className={styles.widget}>
                    <h3 className={styles.widgetTitle}>Rewards & Coupons</h3>
                    <div className={styles.couponList}>
                        <div className={styles.coupon}>
                            <p style={{ fontWeight: 600, fontSize: '0.9rem' }}>20% Off Nutrition Plan</p>
                            <p className={styles.couponCode}>FIT2024</p>
                            <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '4px' }}>Valid until Jan 30</p>
                        </div>
                        <div className={styles.coupon}>
                            <p style={{ fontWeight: 600, fontSize: '0.9rem' }}>Free Virtual PT Session</p>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '8px' }}>
                                <div style={{ height: '4px', flex: 1, background: 'rgba(255,255,255,0.1)', borderRadius: '2px' }}>
                                    <div style={{ width: '85%', height: '100%', background: 'var(--accent-primary)', borderRadius: '2px' }}></div>
                                </div>
                                <span style={{ fontSize: '0.75rem', fontWeight: 700 }}>850/1000</span>
                            </div>
                        </div>
                    </div>
                </div>
            </aside>
        </main>
    );
}

function UsersIcon() {
    return (
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"></path>
            <circle cx="9" cy="7" r="4"></circle>
            <path d="M22 21v-2a4 4 0 0 0-3-3.87"></path>
            <path d="M16 3.13a4 4 0 0 1 0 7.75"></path>
        </svg>
    );
}
