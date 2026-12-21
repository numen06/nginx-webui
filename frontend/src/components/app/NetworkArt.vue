<template>
  <svg viewBox="0 0 580 420" aria-hidden="true" fill="none" class="w-full">
    <defs>
      <pattern id="grid" width="68" height="40" patternUnits="userSpaceOnUse">
        <path d="M0 20 34 0 68 20 34 40Z" stroke="#395369" stroke-opacity=".35" />
      </pattern>
      <radialGradient id="fade">
        <stop offset=".35" stop-color="white" />
        <stop offset="1" stop-color="white" stop-opacity="0" />
      </radialGradient>
      <mask id="floor"><rect width="580" height="420" fill="url(#fade)" /></mask>
      <linearGradient id="deck" x2="1" y2="1">
        <stop stop-color="#205d39" />
        <stop offset="1" stop-color="#122c22" />
      </linearGradient>
      <linearGradient id="rack">
        <stop stop-color="#2b3440" />
        <stop offset=".5" stop-color="#242b36" />
        <stop offset=".51" stop-color="#111720" />
        <stop offset="1" stop-color="#171d29" />
      </linearGradient>
      <g id="server" stroke-linejoin="round">
        <path d="M-53 0v30l53 31 53-31V0" fill="url(#rack)" stroke="#435064" />
        <path d="M-53 0 0-31 53 0 0 31Z" fill="#2a3541" stroke="#556579" />
        <path d="M-36 0 0-21 36 0 0 21Z" fill="#18212c" stroke="#485667" />
        <path d="m-43 15 20 12m-20-6 20 12" stroke="#7a9eb1" stroke-width="2" />
        <path d="m12 36 6-3.5m5-3 6-3.5" stroke="var(--primary)" stroke-width="3" />
      </g>
      <g id="layer" stroke-linejoin="round">
        <path d="M-100 0v23L0 81l100-58V0" fill="url(#rack)" stroke="#418358" />
        <path d="M-100 0 0-58 100 0 0 58Z" fill="url(#deck)" stroke="#4ade80" />
        <path d="m-86 20 16 9m7 4 5 3m7 4 5 3" stroke="var(--primary)" stroke-width="3" />
      </g>
    </defs>
    <rect width="580" height="420" fill="url(#grid)" mask="url(#floor)" />
    <g stroke="#22c55e" stroke-width="1.5" stroke-linejoin="round">
      <path d="m90 140 200 116 200-116M90 332l200-116 200 116" />
      <path d="m125 108 165 96 165-96M125 358l165-96 165 96" stroke-opacity=".5" stroke-dasharray="4 6" />
    </g>
    <g fill="#bbf7d0">
      <circle v-for="([x,y],i) in [[161,181],[422,179],[170,286],[425,294]]" :key="i" :cx="x" :cy="y" r="3" />
    </g>
    <use href="#server" x="90" y="104" />
    <use href="#server" x="490" y="104" />
    <use href="#server" x="90" y="285" />
    <use href="#server" x="490" y="285" />
    <g transform="translate(290 157)">
      <use href="#layer" y="66" />
      <use href="#layer" y="33" />
      <use href="#layer" />
      <path d="M-77 0 0-44 77 0 0 44Z" fill="var(--primary)" />
      <path d="M-23 12V-12L23 12V-12" stroke="#092714" stroke-width="10" stroke-linecap="round" stroke-linejoin="round" />
    </g>
  </svg>
</template>
