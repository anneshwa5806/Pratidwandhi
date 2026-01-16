'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Home, Activity, Users, Utensils, GraduationCap } from 'lucide-react';
import { motion } from 'framer-motion';
import styles from './Navbar.module.css';

export default function Navbar() {
    const pathname = usePathname();

    // Hide Navbar on session pages for immersive mode
    if (pathname?.startsWith('/session')) return null;

    const navItems = [
        { name: 'Home', path: '/', icon: <Home size={20} /> },
        { name: 'Tests', path: '/tests', icon: <Activity size={20} /> },
        { name: 'Community', path: '/community', icon: <Users size={20} /> },
        { name: 'Diet', path: '/diet', icon: <Utensils size={20} /> },
        { name: 'Mentorship', path: '/mentorship', icon: <GraduationCap size={20} /> },
    ];

    return (
        <nav className={styles.navContainer}>
            <div className={styles.navBar}>
                {navItems.map((item) => {
                    const isActive = pathname === item.path;
                    return (
                        <Link key={item.path} href={item.path} className={`${styles.navItem} ${isActive ? styles.navItemActive : ''}`}>
                            {isActive && (
                                <motion.div
                                    layoutId="nav-pill"
                                    className={styles.activeBg}
                                    transition={{ type: "spring", stiffness: 300, damping: 30 }}
                                />
                            )}
                            <span className={styles.navIcon}>{item.icon}</span>
                            <span className={styles.navLabel}>{item.name}</span>
                        </Link>
                    );
                })}
            </div>
        </nav>
    );
}
