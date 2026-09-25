"use client";

import React from "react";

export function Logo({ className = "w-8 h-8" }: { className?: string }) {
  return (
    <div className={`relative flex items-center justify-center ${className}`}>
      <svg
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="w-full h-full"
      >
        {/* Sleek Dark Navy Container */}
        <rect width="40" height="40" rx="10" fill="#0F172A" />

        {/* Minimal Spreadsheet Grid Lines */}
        <path
          d="M11 15H29M11 21H29M11 27H29M17 11V29M23 11V29"
          stroke="#94A3B8"
          strokeWidth="1.25"
          strokeLinecap="round"
          strokeOpacity="0.35"
        />

        {/* Brain Signal Nodes */}
        <circle cx="14" cy="15" r="2" fill="#2DD4BF" />
        <circle cx="26" cy="15" r="2" fill="#FB7185" />
        <circle cx="20" cy="21" r="2.5" fill="#38BDF8" />
        <circle cx="14" cy="27" r="2" fill="#FB7185" />
        <circle cx="26" cy="27" r="2" fill="#2DD4BF" />

        {/* Intersecting Vector Path */}
        <path
          d="M14 15L20 21L26 15M14 27L20 21L26 27"
          stroke="#FFFFFF"
          strokeWidth="1.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {/* Coral Accent Corner Dot */}
        <circle cx="31" cy="9" r="2.5" fill="#FB7185" />
      </svg>
    </div>
  );
}
