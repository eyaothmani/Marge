# src/pdf_summarizer/infrastructure/video/teacher.py

"""The teacher who explains the course from the margin of the notebook.

An original character drawn in SVG, on a 200 x 230 grid. The frontend shows the same one:
frontend/src/shared/ui/Teacher.tsx.
"""

MOUTHS = (
    '<path d="M86 131 Q100 141 114 131" fill="none" stroke="#7a2b35" stroke-width="4"/>',
    '<path d="M87 130 Q100 134 113 130 Q100 146 87 130 Z" fill="#7a2b35"/>',
    '<path d="M86 129 Q100 132 114 129 Q111 151 100 151 Q89 151 86 129 Z" fill="#7a2b35"/>'
    '<path d="M92 145 Q100 140 108 145 Q104 150 100 150 Q96 150 92 145 Z" fill="#e2707f"/>',
    '<path d="M84 127 Q100 130 116 127 Q114 158 100 158 Q86 158 84 127 Z" fill="#7a2b35"/>'
    '<path d="M88 130 L112 130 L111 134 L89 134 Z" fill="#ffffff"/>'
    '<path d="M91 150 Q100 142 109 150 Q105 157 100 157 Q95 157 91 150 Z" fill="#e2707f"/>',
)

LINE = 'stroke-linecap="round" stroke-linejoin="round"'


def teacher_svg(mouth: int, blink: bool, look: int) -> str:
    """`mouth` goes from 0 (closed) to 3 (wide open); `look` moves the eyes sideways."""
    if blink:
        eyes = (
            '<path d="M70 101 Q78 106 86 101 M114 101 Q122 106 130 101" '
            f'fill="none" stroke="#2a1b18" stroke-width="4" {LINE}/>'
        )
    else:
        eyes = "".join(
            f'<ellipse cx="{x}" cy="101" rx="9.5" ry="8" fill="#ffffff"/>'
            f'<circle cx="{x + look}" cy="101" r="5.8" fill="#2a1b18"/>'
            f'<circle cx="{x + look + 2}" cy="99" r="1.8" fill="#ffffff"/>'
            f'<path d="M{x - 10} 97 Q{x} 89 {x + 10} 97" fill="none" stroke="#2a1b18" '
            f'stroke-width="3.6" {LINE}/>'
            for x in (78, 122)
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="200" height="230"
viewBox="0 0 200 230">
<circle cx="112" cy="27" r="23" fill="#33211d"/>
<g {LINE}><path d="M76 44 L150 6" stroke="#f2b632" stroke-width="8"/>
<path d="M150 6 L158 2" stroke="#33211d" stroke-width="5"/>
<path d="M76 44 L70 47" stroke="#e2506a" stroke-width="8"/></g>
<path d="M100 32 C52 32 38 70 42 112 C44 140 40 152 50 160 L150 160 C160 152 156 140 158 112
C162 70 148 32 100 32 Z" fill="#33211d"/>
<path d="M14 230 C16 190 46 178 78 172 L122 172 C154 178 184 190 186 230 Z" fill="#1d2c6e"/>
<path d="M80 150 L120 150 L122 176 L100 200 L78 176 Z" fill="#cf9168"/>
<path d="M78 172 L100 200 L88 214 L68 178 Z M122 172 L100 200 L112 214 L132 178 Z" fill="#ffffff"/>
<path d="M56 92 C56 62 74 52 100 52 C126 52 144 62 144 92 C144 132 126 164 100 164
C74 164 56 132 56 92 Z" fill="#e3a77e"/>
<path d="M54 98 C50 66 66 44 100 42 C134 44 150 66 146 98 C142 82 132 72 116 66 C104 76 74 76 64 74
C58 80 56 88 54 98 Z" fill="#33211d"/>
<ellipse cx="70" cy="122" rx="8" ry="5" fill="#e58f79"/>
<ellipse cx="130" cy="122" rx="8" ry="5" fill="#e58f79"/>
<path d="M68 82 Q78 77 88 81 M112 81 Q122 77 132 82" fill="none" stroke="#33211d"
stroke-width="4" {LINE}/>
{eyes}
<g fill="none" stroke="#e2506a" stroke-width="3.6"><circle cx="78" cy="101" r="17"/>
<circle cx="122" cy="101" r="17"/><path d="M95 99 Q100 95 105 99"/></g>
<path d="M99 106 Q95 118 101 119" fill="none" stroke="#c07f58" stroke-width="3" {LINE}/>
{MOUTHS[mouth]}
</svg>"""
