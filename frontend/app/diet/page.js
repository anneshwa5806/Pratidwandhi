'use client';

import { useState, useRef } from 'react';
import { motion } from 'framer-motion';
import { Send, Leaf, Droplets, Flame, Paperclip, X } from 'lucide-react';
import styles from './diet.module.css';

export default function DietPage() {
    const [messages, setMessages] = useState([
        { role: 'ai', text: 'Hello! I am your personal Pratidwandhi AI Nutritionist. You can upload your test analysis PDF for a personalized plan. How can I help you today?' }
    ]);
    const [input, setInput] = useState('');
    const [selectedFile, setSelectedFile] = useState(null);
    const [isLoading, setIsLoading] = useState(false);
    const fileInputRef = useRef(null);

    const handleFileSelect = (e) => {
        if (e.target.files && e.target.files[0]) {
            const file = e.target.files[0];
            if (file.type === 'application/pdf') {
                setSelectedFile(file);
            } else {
                alert('Please upload a PDF file.');
            }
        }
    };

    const clearFile = () => {
        setSelectedFile(null);
        if (fileInputRef.current) {
            fileInputRef.current.value = '';
        }
    };

    const handleSend = async () => {
        if ((!input.trim() && !selectedFile) || isLoading) return;

        const userMsgText = input;
        const currentFile = selectedFile;

        // Optimistically add user message
        const newMsg = {
            role: 'user',
            text: userMsgText + (currentFile ? ` [Attached: ${currentFile.name}]` : '')
        };
        setMessages(prev => [...prev, newMsg]);

        setInput('');
        clearFile();
        setIsLoading(true);

        try {
            const formData = new FormData();
            formData.append('user_id', 'user_123'); // Simple user ID for now
            formData.append('message', userMsgText || 'Please analyze this report.');
            if (currentFile) {
                formData.append('file', currentFile);
            }

            // Using NEXT_PUBLIC_API_URL if available, else localhost
            const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
            const res = await fetch(`${API_URL}/diet/chat`, {
                method: 'POST',
                body: formData,
            });

            if (!res.ok) throw new Error('Failed to fetch response');

            const data = await res.json();

            setMessages(prev => [...prev, {
                role: 'ai',
                text: data.response
            }]);
        } catch (error) {
            console.error(error);
            setMessages(prev => [...prev, {
                role: 'ai',
                text: 'Sorry, I encountered an error. Please try again.'
            }]);
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <main className={styles.main}>
            <div className={styles.contentWrapper}>
                {/* Stats Bar */}
                <div className={styles.statsBar}>
                    <div className={styles.statCard}>
                        <Flame className="text-orange-500" />
                        <div>
                            <div className={styles.statVal}>2,450</div>
                            <div className={styles.statLbl}>Calories Left</div>
                        </div>
                    </div>
                    <div className={styles.statCard}>
                        <Droplets className="text-blue-500" />
                        <div>
                            <div className={styles.statVal}>1.5L</div>
                            <div className={styles.statLbl}>Water Intake</div>
                        </div>
                    </div>
                    <div className={styles.statCard}>
                        <Leaf className="text-green-500" />
                        <div>
                            <div className={styles.statVal}>140g</div>
                            <div className={styles.statLbl}>Protein Goal</div>
                        </div>
                    </div>
                </div>

                {/* Chat Interface */}
                <div className={styles.chatContainer}>
                    <div className={styles.chatHeader}>
                        <h2>Pratidwandhi Dietary Assistant</h2>
                        <span className={styles.status}>Online</span>
                    </div>

                    <div className={styles.messages}>
                        {messages.map((msg, i) => (
                            <motion.div
                                key={i}
                                className={`${styles.message} ${msg.role === 'user' ? styles.userMsg : styles.aiMsg}`}
                                initial={{ opacity: 0, y: 10 }}
                                animate={{ opacity: 1, y: 0 }}
                            >
                                {msg.text.split('\n').map((line, idx) => (
                                    <p key={idx} style={{ margin: '4px 0' }}>{line}</p>
                                ))}
                            </motion.div>
                        ))}
                        {isLoading && (
                            <motion.div className={`${styles.message} ${styles.aiMsg}`}>
                                <span className={styles.typingDot}>.</span>
                                <span className={styles.typingDot}>.</span>
                                <span className={styles.typingDot}>.</span>
                            </motion.div>
                        )}
                    </div>

                    {/* Input Area */}
                    <div className={styles.inputArea}>
                        {/* File Attachment UI */}
                        {selectedFile && (
                            <div className={styles.filePreview}>
                                <span>{selectedFile.name}</span>
                                <button onClick={clearFile} className={styles.removeFileBtn}>
                                    <X size={14} />
                                </button>
                            </div>
                        )}

                        <input
                            type="file"
                            accept=".pdf"
                            ref={fileInputRef}
                            style={{ display: 'none' }}
                            onChange={handleFileSelect}
                        />

                        <button
                            className={styles.attachBtn}
                            onClick={() => fileInputRef.current?.click()}
                            title="Attach PDF Report"
                        >
                            <Paperclip size={20} />
                        </button>

                        <input
                            type="text"
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            onKeyPress={(e) => e.key === 'Enter' && handleSend()}
                            placeholder={selectedFile ? "Add a message..." : "Ask for advice..."}
                            className={styles.input}
                            disabled={isLoading}
                        />
                        <button
                            onClick={handleSend}
                            className={styles.sendBtn}
                            disabled={isLoading}
                        >
                            <Send size={20} />
                        </button>
                    </div>
                </div>
            </div>
        </main>
    );
}
