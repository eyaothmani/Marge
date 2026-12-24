interface TeacherProps {
  size?: number;
}

/** The teacher of the videos. Same drawing as backend/.../video/teacher.py. */
export function Teacher({ size = 120 }: TeacherProps) {
  return (
    <svg
      className="teacher"
      viewBox="0 0 200 230"
      width={size}
      height={size * 1.15}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <circle cx="112" cy="27" r="23" fill="#33211d" />
      <path d="M76 44 L150 6" stroke="#f2b632" strokeWidth="8" />
      <path d="M150 6 L158 2" stroke="#33211d" strokeWidth="5" />
      <path
        d="M100 32 C52 32 38 70 42 112 C44 140 40 152 50 160 L150 160 C160 152 156 140 158 112 C162 70 148 32 100 32 Z"
        fill="#33211d"
      />
      <path
        d="M14 230 C16 190 46 178 78 172 L122 172 C154 178 184 190 186 230 Z"
        fill="#1d2c6e"
      />
      <path d="M80 150 L120 150 L122 176 L100 200 L78 176 Z" fill="#cf9168" />
      <path
        d="M78 172 L100 200 L88 214 L68 178 Z M122 172 L100 200 L112 214 L132 178 Z"
        fill="#ffffff"
      />
      <path
        d="M56 92 C56 62 74 52 100 52 C126 52 144 62 144 92 C144 132 126 164 100 164 C74 164 56 132 56 92 Z"
        fill="#e3a77e"
      />
      <path
        d="M54 98 C50 66 66 44 100 42 C134 44 150 66 146 98 C142 82 132 72 116 66 C104 76 74 76 64 74 C58 80 56 88 54 98 Z"
        fill="#33211d"
      />
      <ellipse cx="70" cy="122" rx="8" ry="5" fill="#e58f79" />
      <ellipse cx="130" cy="122" rx="8" ry="5" fill="#e58f79" />
      <path
        d="M68 82 Q78 77 88 81 M112 81 Q122 77 132 82"
        fill="none"
        stroke="#33211d"
        strokeWidth="4"
      />
      {[78, 122].map((x) => (
        <g key={x}>
          <ellipse cx={x} cy="101" rx="9.5" ry="8" fill="#ffffff" />
          <circle cx={x} cy="101" r="5.8" fill="#2a1b18" />
          <circle cx={x + 2} cy="99" r="1.8" fill="#ffffff" />
          <path
            d={`M${x - 10} 97 Q${x} 89 ${x + 10} 97`}
            fill="none"
            stroke="#2a1b18"
            strokeWidth="3.6"
          />
        </g>
      ))}
      <g fill="none" stroke="#e2506a" strokeWidth="3.6">
        <circle cx="78" cy="101" r="17" />
        <circle cx="122" cy="101" r="17" />
        <path d="M95 99 Q100 95 105 99" />
      </g>
      <path
        d="M99 106 Q95 118 101 119"
        fill="none"
        stroke="#c07f58"
        strokeWidth="3"
      />
      <path
        d="M86 131 Q100 141 114 131"
        fill="none"
        stroke="#7a2b35"
        strokeWidth="4"
      />
    </svg>
  );
}
