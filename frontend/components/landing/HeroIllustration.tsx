"use client";

import React from "react";
import { motion } from "framer-motion";

export function HeroIllustration() {
  return (
    <div className="relative w-full max-w-lg mx-auto flex items-center justify-center p-4">
      {/* Background Soft Fluid Glow */}
      <div className="absolute inset-0 bg-gradient-to-tr from-teal-200/50 via-sky-200/40 to-rose-200/30 rounded-full blur-3xl opacity-70 transform scale-110" />

      {/* Main SVG Vector Illustration */}
      <motion.svg
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.6, ease: "easeOut" }}
        viewBox="0 0 520 420"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="w-full h-auto relative z-10 drop-shadow-xl"
      >
        {/* Soft Background Wave Container */}
        <path
          d="M480 220C480 320 380 390 260 390C140 390 40 320 40 220C40 120 140 50 260 50C380 50 480 120 480 220Z"
          fill="#E0F2FE"
          fillOpacity="0.6"
        />

        {/* Dashboard Main Canvas Window */}
        <rect
          x="120"
          y="70"
          width="320"
          height="230"
          rx="20"
          fill="#FFFFFF"
          stroke="#CBD5E1"
          strokeWidth="2"
        />
        {/* Top Window Bar */}
        <rect x="120" y="70" width="320" height="36" rx="20" fill="#F8FAFC" />
        <circle cx="145" cy="88" r="5" fill="#FB7185" />
        <circle cx="162" cy="88" r="5" fill="#FBBF24" />
        <circle cx="179" cy="88" r="5" fill="#34D399" />
        <rect x="210" y="81" width="120" height="14" rx="7" fill="#E2E8F0" />

        {/* Metric Cards inside Canvas */}
        <rect x="140" y="125" width="85" height="60" rx="12" fill="#F0FDFA" stroke="#2DD4BF" strokeWidth="1.5" />
        <rect x="155" y="140" width="40" height="8" rx="4" fill="#99F6E4" />
        <rect x="155" y="156" width="55" height="14" rx="7" fill="#0D9488" />

        <rect x="238" y="125" width="85" height="60" rx="12" fill="#F0F9FF" stroke="#38BDF8" strokeWidth="1.5" />
        <rect x="253" y="140" width="40" height="8" rx="4" fill="#BAE6FD" />
        <rect x="253" y="156" width="55" height="14" rx="7" fill="#0284C7" />

        <rect x="336" y="125" width="85" height="60" rx="12" fill="#FFF1F2" stroke="#FB7185" strokeWidth="1.5" />
        <rect x="351" y="140" width="40" height="8" rx="4" fill="#FECDD3" />
        <rect x="351" y="156" width="55" height="14" rx="7" fill="#E11D48" />

        {/* Recharts Bar Chart Area */}
        <rect x="140" y="200" width="281" height="80" rx="12" fill="#F8FAFC" />
        <rect x="165" y="235" width="18" height="35" rx="4" fill="#38BDF8" />
        <rect x="195" y="220" width="18" height="50" rx="4" fill="#0D9488" />
        <rect x="225" y="245" width="18" height="25" rx="4" fill="#FB7185" />
        <rect x="255" y="210" width="18" height="60" rx="4" fill="#6366F1" />
        <rect x="285" y="230" width="18" height="40" rx="4" fill="#2DD4BF" />
        <rect x="315" y="215" width="18" height="55" rx="4" fill="#F43F5E" />
        <rect x="345" y="240" width="18" height="30" rx="4" fill="#0284C7" />
        <rect x="375" y="225" width="18" height="45" rx="4" fill="#A855F7" />

        {/* Floating Interactive Badge Card 1 */}
        <g className="animate-bounce" style={{ animationDuration: "6s" }}>
          <rect x="50" y="110" width="130" height="55" rx="16" fill="#FFFFFF" stroke="#2DD4BF" strokeWidth="2" />
          <circle cx="75" cy="137" r="14" fill="#CCFBF1" />
          <path d="M70 137L74 141L81 133" stroke="#0D9488" strokeWidth="2" strokeLinecap="round" />
          <rect x="98" y="126" width="65" height="8" rx="4" fill="#94A3B8" />
          <rect x="98" y="140" width="45" height="8" rx="4" fill="#2DD4BF" />
        </g>

        {/* Floating Interactive Badge Card 2 (Bottom Right Coral) */}
        <g className="animate-bounce" style={{ animationDuration: "5s", animationDelay: "1s" }}>
          <rect x="310" y="270" width="160" height="60" rx="16" fill="#FFFFFF" stroke="#FB7185" strokeWidth="2" />
          <circle cx="338" cy="300" r="14" fill="#FFE4E6" />
          <path d="M333 300H343M338 295V305" stroke="#E11D48" strokeWidth="2" strokeLinecap="round" />
          <rect x="362" y="289" width="85" height="8" rx="4" fill="#0F172A" />
          <rect x="362" y="303" width="60" height="8" rx="4" fill="#FB7185" />
        </g>
      </motion.svg>
    </div>
  );
}
