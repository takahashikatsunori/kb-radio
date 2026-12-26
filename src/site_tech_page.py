"""Render docs/tech.html: renewed 7-chapter technical architecture guide + Neon-san dialogue player."""

from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path
import re
from string import Template
import subprocess
from typing import Any

import imageio_ffmpeg

DEMO_SLOT_SPECS: tuple[dict[str, str], ...] = (
    {
        "id": "reading_raw",
        "filename": "demo_reading_raw.mp3",
        "pair": "reading",
        "side": "A",
        "label": "実験①A（かな開きなし）",
    },
    {
        "id": "reading_opt",
        "filename": "demo_reading_opt.mp3",
        "pair": "reading",
        "side": "B",
        "label": "実験①B（かな開き最適化）",
    },
    {
        "id": "emotion_flat",
        "filename": "demo_emotion_flat.mp3",
        "pair": "emotion",
        "side": "A",
        "label": "実験②A（感情表現なし）",
    },
    {
        "id": "emotion_rich",
        "filename": "demo_emotion_rich.mp3",
        "pair": "emotion",
        "side": "B",
        "label": "実験②B（感情表現あり）",
    },
)

TECH_CSS = """
.tech-hero {
  padding: 0.98rem 1.08rem 1.05rem;
  border-left: 4px solid #0891b2;
  background: linear-gradient(135deg, #ecfeff 0%, #f8fafc 58%, #f0fdf4 100%);
}
.tech-hero-badge {
  display: inline-block;
  font-size: 0.74rem;
  font-weight: 800;
  padding: 0.18rem 0.68rem;
  border-radius: 999px;
  background: #0891b2;
  color: #ffffff;
  margin-bottom: 0.38rem;
  letter-spacing: 0.02em;
}
.tech-hero h2 {
  margin: 0.1rem 0 0.38rem;
  font-size: clamp(1.06rem, 4vw, 1.38rem);
  color: #164e63;
  line-height: 1.36;
}
.tech-hero p {
  margin: 0;
  font-size: 0.88rem;
  color: var(--ink);
  line-height: 1.68;
}
.tech-stats-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.42rem;
  margin-top: 0.78rem;
}
.tech-stat-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  font-size: 0.76rem;
  font-weight: 700;
  padding: 0.26rem 0.66rem;
  border-radius: 999px;
  background: #ffffff;
  color: #0e7490;
  border: 1px solid #bae6fd;
  box-shadow: 0 1px 3px rgba(14, 116, 144, 0.08);
}
.tech-stat-pill.is-forest {
  color: var(--forest-dark);
  border-color: #bbf7d0;
  background: #f0fdf4;
}
.tech-stat-pill.is-amber {
  color: #92400e;
  border-color: #fde68a;
  background: #fffbeb;
}
.tech-stat-pill.is-violet {
  color: #5b21b6;
  border-color: #ddd6fe;
  background: #f5f3ff;
}
.tech-stat-pill.is-rose {
  color: #9d174d;
  border-color: #fbcfe8;
  background: #fdf2f8;
}
.toc-card {
  padding: 0.8rem 0.95rem;
}
.toc-title {
  font-size: 0.78rem;
  font-weight: 700;
  color: var(--muted);
  margin: 0 0 0.46rem;
}
.toc-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.38rem;
}
.toc-pill {
  text-decoration: none;
  font-size: 0.78rem;
  font-weight: 700;
  padding: 0.31rem 0.66rem;
  border-radius: 999px;
  background: #fff;
  border: 1px solid var(--border);
  color: var(--forest-dark);
  transition: background 0.15s, border-color 0.15s;
}
.toc-pill:hover {
  background: var(--forest-soft);
  border-color: var(--forest);
}
.toc-pill.is-audio {
  background: #ecfeff;
  border-color: #67e8f9;
  color: #0e7490;
}
.toc-pill.is-demo {
  background: #fdf2f8;
  border-color: #f9a8d4;
  color: #9d174d;
}
.demo-lab-wrap {
  scroll-margin-top: 1rem;
  border: 1.5px solid #f9a8d4;
  border-radius: 14px;
  background: linear-gradient(180deg, #fff5f8 0%, #ffffff 34%);
  padding: 0.96rem 1.02rem 1.06rem;
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}
.demo-lab-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.48rem;
}
.demo-lab-head h3 {
  margin: 0 !important;
  border-bottom: none !important;
  padding-bottom: 0 !important;
  color: #9d174d !important;
  font-size: 1.02rem !important;
}
.demo-lab-sub {
  margin: 0;
  font-size: 0.85rem;
  color: #475569;
  line-height: 1.62;
}
.demo-status-bar {
  font-size: 0.81rem;
  font-weight: 700;
  color: #831843;
  background: #fce7f3;
  border: 1px solid #fbcfe8;
  border-radius: 9px;
  padding: 0.46rem 0.72rem;
  line-height: 1.48;
}
.demo-status-bar.is-active {
  background: #831843;
  border-color: #831843;
  color: #ffffff;
}
.demo-exp-card {
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  background: #ffffff;
  padding: 0.85rem 0.9rem;
  display: flex;
  flex-direction: column;
  gap: 0.68rem;
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
}
.demo-exp-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.52rem;
}
.demo-exp-title {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.42rem;
  font-weight: 800;
  font-size: 0.94rem;
  color: #0f172a;
}
.demo-exp-badge {
  display: inline-block;
  font-size: 0.72rem;
  font-weight: 800;
  padding: 0.14rem 0.54rem;
  border-radius: 999px;
  background: #fdf2f8;
  color: #9d174d;
  border: 1px solid #fbcfe8;
}
.demo-ab-btn {
  appearance: none;
  border: 1.5px solid #be185d;
  background: #be185d;
  color: #ffffff;
  font-size: 0.8rem;
  font-weight: 800;
  padding: 0.4rem 0.84rem;
  border-radius: 999px;
  cursor: pointer;
  transition: background 0.15s, border-color 0.15s, transform 0.1s;
}
.demo-ab-btn:hover:not(:disabled) {
  background: #9d174d;
  border-color: #9d174d;
}
.demo-ab-btn.is-playing {
  background: #0f172a;
  border-color: #0f172a;
}
.demo-ab-btn:disabled, .demo-play-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.demo-quote-box {
  background: #f8fafc;
  border: 1px dashed #cbd5e1;
  border-radius: 8px;
  padding: 0.48rem 0.72rem;
  font-size: 0.83rem;
  color: #334155;
  line-height: 1.56;
}
.demo-quote-box strong {
  color: #0f172a;
  font-size: 0.78rem;
  margin-right: 0.35rem;
}
.demo-pair-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.68rem;
}
.demo-clip-card {
  border: 1.5px solid #cbd5e1;
  border-radius: 10px;
  background: #fcfcfd;
  padding: 0.72rem 0.78rem;
  display: flex;
  flex-direction: column;
  gap: 0.46rem;
  transition: border-color 0.18s, box-shadow 0.18s, background 0.18s;
}
.demo-clip-card.is-recommended {
  border-color: #86efac;
  background: #f7fef9;
}
.demo-clip-card.is-playing {
  border-color: #db2777 !important;
  background: #fff1f5 !important;
  box-shadow: 0 0 0 3px rgba(219, 39, 119, 0.14);
}
.demo-clip-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.42rem;
  flex-wrap: wrap;
}
.demo-side-pill {
  font-size: 0.74rem;
  font-weight: 800;
  padding: 0.16rem 0.56rem;
  border-radius: 999px;
  background: #e2e8f0;
  color: #334155;
}
.demo-clip-card.is-recommended .demo-side-pill {
  background: #dcfce7;
  color: #166534;
}
.demo-play-btn {
  appearance: none;
  border: 1.5px solid #0e7490;
  background: #ffffff;
  color: #0e7490;
  font-size: 0.78rem;
  font-weight: 800;
  padding: 0.34rem 0.72rem;
  border-radius: 999px;
  cursor: pointer;
  transition: background 0.15s, color 0.15s, border-color 0.15s;
}
.demo-play-btn:hover:not(:disabled) {
  background: #ecfeff;
}
.demo-clip-card.is-recommended .demo-play-btn {
  border-color: #166534;
  color: #166534;
}
.demo-clip-card.is-recommended .demo-play-btn:hover:not(:disabled) {
  background: #dcfce7;
}
.demo-clip-card.is-playing .demo-play-btn {
  background: #db2777;
  border-color: #db2777;
  color: #ffffff;
}
.demo-meta-label {
  font-size: 0.71rem;
  font-weight: 800;
  color: #64748b;
  letter-spacing: 0.02em;
}
.demo-meta-text {
  font-size: 0.8rem;
  line-height: 1.58;
  color: #1e293b;
  background: #f1f5f9;
  border-radius: 7px;
  padding: 0.42rem 0.56rem;
  word-break: break-word;
}
.demo-meta-text.is-style {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.73rem;
  color: #334155;
}
.demo-tag-pill {
  display: inline-block;
  background: #fce7f3;
  color: #9d174d;
  border: 1px solid #f9a8d4;
  border-radius: 5px;
  padding: 0.02rem 0.34rem;
  font-size: 0.72rem;
  font-weight: 800;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  margin: 0 0.08rem;
}
.demo-point-note {
  margin: 0;
  font-size: 0.79rem;
  color: #475569;
  line-height: 1.54;
}
.demo-lab-footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.55rem;
}
.demo-jump-talk-btn {
  appearance: none;
  border: 1.5px solid #0891b2;
  background: #ecfeff;
  color: #0e7490;
  font-size: 0.81rem;
  font-weight: 800;
  padding: 0.46rem 0.88rem;
  border-radius: 999px;
  cursor: pointer;
}
.demo-jump-talk-btn:hover {
  background: #cffafe;
}
.demo-lab-wrap, .demo-exp-card, .demo-clip-card {
  min-width: 0;
  max-width: 100%;
}
.speaker-neon {
  background: #ecfeff;
  color: #0e7490;
}
.tech-chapter {
  scroll-margin-top: 1rem;
}
.tech-body {
  padding: 0.98rem 1.08rem 1.18rem;
  display: flex;
  flex-direction: column;
  gap: 0.88rem;
  font-size: 0.92rem;
  line-height: 1.76;
}
.tech-body h3 {
  margin: 0.25rem 0 0.08rem;
  font-size: 1rem;
  color: var(--forest-dark);
  border-bottom: 2px solid var(--forest-soft);
  padding-bottom: 0.22rem;
}
.tech-body p {
  margin: 0;
}
.tech-body ul {
  margin: 0.08rem 0;
  padding-left: 1.25rem;
}
.tech-body li {
  margin-bottom: 0.3rem;
}
.beginner-box {
  background: #fffbeb;
  border: 1px solid #fde68a;
  border-left: 4px solid var(--amber);
  border-radius: 10px;
  padding: 0.74rem 0.92rem;
  font-size: 0.86rem;
  line-height: 1.68;
}
.beginner-box strong {
  color: #92400e;
  display: block;
  margin-bottom: 0.2rem;
}
.tech-spec-box {
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  border-left: 4px solid #0891b2;
  border-radius: 10px;
  padding: 0.74rem 0.92rem;
  font-size: 0.85rem;
  line-height: 1.66;
}
.tech-spec-box strong {
  color: #0e7490;
}
.diagram-figure {
  margin: 0.2rem 0;
  background: #ffffff;
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 0.65rem;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}
.diagram-figure svg {
  width: 100%;
  height: auto;
  display: block;
}
.diagram-caption {
  margin-top: 0.45rem;
  font-size: 0.78rem;
  color: var(--muted);
  text-align: center;
  font-weight: 600;
}
.code-sample {
  background: #0f172a;
  color: #e2e8f0;
  border-radius: 10px;
  padding: 0.82rem 0.96rem;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.78rem;
  line-height: 1.62;
  overflow-x: auto;
  white-space: pre;
}
.code-comment { color: #7dd3fc; }
.tech-table-wrap {
  width: 100%;
  overflow-x: auto;
  border: 1px solid var(--border);
  border-radius: 10px;
}
.tech-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.82rem;
  min-width: 540px;
}
.tech-table th, .tech-table td {
  padding: 0.56rem 0.72rem;
  border-bottom: 1px solid var(--border);
  text-align: left;
  vertical-align: top;
}
.tech-table th {
  background: #f3f5f2;
  color: var(--forest-dark);
  font-weight: 800;
}
.tech-table tr:last-child td { border-bottom: none; }
.tech-grid-2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
}
.tech-grid-3 {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.72rem;
}
.tech-mini-card {
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 0.74rem 0.86rem;
  background: #fcfcfa;
  font-size: 0.84rem;
  line-height: 1.62;
}
.tech-mini-card h4 {
  margin: 0 0 0.28rem;
  font-size: 0.9rem;
  color: var(--forest-dark);
}
.tech-mini-card.is-accent-cyan {
  border-top: 3px solid #0891b2;
  background: #f8feff;
}
.tech-mini-card.is-accent-amber {
  border-top: 3px solid #d97706;
  background: #fffdf6;
}
.tech-mini-card.is-accent-violet {
  border-top: 3px solid #7c3aed;
  background: #fbfaff;
}
.tech-mini-card.is-accent-forest {
  border-top: 3px solid #1b5e3c;
  background: #f7fcf9;
}
.tech-mini-card.is-accent-rose {
  border-top: 3px solid #e11d48;
  background: #fff8f9;
}
.tech-badge-inline {
  display: inline-block;
  font-size: 0.7rem;
  font-weight: 800;
  padding: 0.1rem 0.45rem;
  border-radius: 999px;
  margin-right: 0.25rem;
  background: #e0f2fe;
  color: #0369a1;
  vertical-align: middle;
}
.tech-badge-inline.is-new {
  background: #fce7f3;
  color: #9d174d;
}
.tech-badge-inline.is-upd {
  background: #fef3c7;
  color: #92400e;
}
.tech-cta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-top: 0.25rem;
}
.tech-chapter, .tech-body, .tech-body > *, .tech-mini-card, .beginner-box, .tech-spec-box, .diagram-figure, .code-sample, .tech-table-wrap {
  min-width: 0;
  max-width: 100%;
}
.tech-body code, .tech-table code {
  overflow-wrap: anywhere;
  word-break: break-word;
  background: #f1f5f9;
  padding: 0.08rem 0.3rem;
  border-radius: 4px;
  font-size: 0.84em;
}
.tech-chapter .section-head .hint {
  font-size: 0.74rem;
  font-weight: 700;
  background: #eef2f6;
  color: #334155;
  padding: 0.16rem 0.56rem;
  border-radius: 999px;
}
.diagram-scroll {
  width: 100%;
  max-width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}
.diagram-swipe-hint {
  display: none;
  font-size: 0.72rem;
  color: var(--muted);
  text-align: center;
  margin-bottom: 0.35rem;
}
.tech-player-wrap {
  border-top: 4px solid #0891b2;
}
.tech-transcript-wrap {
  max-height: 54vh;
  overflow-y: auto;
  padding: 0.8rem 0.95rem 1.2rem;
}
.audio-pending-banner.is-info {
  background: #ecfeff;
  border-color: #22d3ee;
  color: #155e75;
}
@media (max-width: 820px) {
  .tech-grid-3 {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 720px) {
  .tech-grid-2, .tech-grid-3, .demo-pair-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .demo-ab-btn, .demo-jump-talk-btn {
    width: 100%;
    text-align: center;
  }
  .tech-transcript-wrap {
    max-height: 60vh;
  }
}
@media (max-width: 640px) {
  .tech-chapter .section-head, .tech-player-wrap > .section-head {
    flex-direction: column;
    align-items: flex-start;
    gap: 0.28rem;
  }
  .tech-chapter .section-head h2, .tech-player-wrap > .section-head h2 {
    flex: 0 0 auto;
    width: 100%;
  }
  .diagram-swipe-hint {
    display: block;
  }
  .diagram-scroll svg {
    min-width: 640px;
  }
}
"""

SVG_DIAGRAM_1 = Template("""
<svg viewBox="0 0 860 325" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="毎朝・毎晩・毎週まわるAIオーケストレーション3サイクル全体図">
  <defs>
    <marker id="arr1" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
    <marker id="arr1c" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0891b2"/>
    </marker>
    <linearGradient id="bg1" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#f8fafc"/>
      <stop offset="55%" stop-color="#ecfeff"/>
      <stop offset="100%" stop-color="#f0fdf4"/>
    </linearGradient>
  </defs>
  <rect width="860" height="325" rx="14" fill="url(#bg1)"/>
  <text x="430" y="28" text-anchor="middle" font-family="sans-serif" font-size="15" font-weight="800" fill="#0f172a">毎朝・毎晩・毎週まわる 3つの自動運行サイクルとAIオーケストレーション</text>

  <!-- Cycle 1: Morning Radio -->
  <rect x="22" y="48" width="256" height="122" rx="12" fill="#ffffff" stroke="#0284c7" stroke-width="2"/>
  <rect x="22" y="48" width="256" height="30" rx="12" fill="#0284c7"/>
  <text x="150" y="68" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="700" fill="#ffffff">サイクル①：毎朝 放送制作ライン</text>
  <text x="36" y="98" font-family="sans-serif" font-size="11" font-weight="700" fill="#0369a1">1. 天気・地震API ＆ 祝日15分判定</text>
  <text x="36" y="117" font-family="sans-serif" font-size="11" font-weight="700" fill="#0369a1">2. 台本執筆・一次情報裏取り・品質検査</text>
  <text x="36" y="136" font-family="sans-serif" font-size="11" font-weight="700" fill="#0369a1">3. Gemini 3.8 Flash TTS ＋ 数式BGM</text>
  <text x="36" y="155" font-family="sans-serif" font-size="10.5" fill="#475569">4. -16 LUFS MP3 ＋ 同期タイムライン</text>

  <!-- Cycle 2: Nightly 19:00 Patrol -->
  <rect x="302" y="48" width="256" height="122" rx="12" fill="#ffffff" stroke="#d97706" stroke-width="2"/>
  <rect x="302" y="48" width="256" height="30" rx="12" fill="#d97706"/>
  <text x="430" y="68" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="700" fill="#ffffff">サイクル②：毎晩19時 巡回取材ライン</text>
  <text x="316" y="98" font-family="sans-serif" font-size="11" font-weight="700" fill="#b45309">高頻度$HIGH_COUNTか所(毎日10件)＋低頻度$LOW_COUNT(5件)</text>
  <text x="316" y="117" font-family="sans-serif" font-size="11" font-weight="700" fill="#b45309">公式一次ソースの二段階ファクトチェック</text>
  <text x="316" y="136" font-family="sans-serif" font-size="10.5" fill="#475569">• 変化あり：取材手帳記事・発見メモを追記</text>
  <text x="316" y="155" font-family="sans-serif" font-size="10.5" fill="#475569">• 変化なし：確認日だけ軽くチェックイン</text>

  <!-- Cycle 3: Weekly Editor & Banner -->
  <rect x="582" y="48" width="256" height="122" rx="12" fill="#ffffff" stroke="#7c3aed" stroke-width="2"/>
  <rect x="582" y="48" width="256" height="30" rx="12" fill="#7c3aed"/>
  <text x="710" y="68" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="700" fill="#ffffff">サイクル③：毎週 編成＆季節アート</text>
  <text x="596" y="98" font-family="sans-serif" font-size="11" font-weight="700" fill="#5b21b6">編集長AIが2週間先を調査・週間軸を策定</text>
  <text x="596" y="117" font-family="sans-serif" font-size="11" font-weight="700" fill="#5b21b6">実写3枚参照の週次季節バナー (A/B/C案)</text>
  <text x="596" y="136" font-family="sans-serif" font-size="10.5" fill="#475569">• 5軸目視QCで最高品質の1枚を採用</text>
  <text x="596" y="155" font-family="sans-serif" font-size="10.5" fill="#475569">• スポット水彩画＆防災地図も順次拡充</text>

  <!-- Arrows down into Shared Memory Hub -->
  <line x1="150" y1="170" x2="150" y2="202" stroke="#475569" stroke-width="2" marker-end="url(#arr1)"/>
  <line x1="430" y1="170" x2="430" y2="202" stroke="#475569" stroke-width="2" marker-end="url(#arr1)"/>
  <line x1="710" y1="170" x2="710" y2="202" stroke="#475569" stroke-width="2" marker-end="url(#arr1)"/>

  <!-- Shared Brain / Database -->
  <rect x="64" y="206" width="446" height="92" rx="12" fill="#ffffff" stroke="#0891b2" stroke-width="2.2"/>
  <rect x="64" y="206" width="446" height="28" rx="12" fill="#0891b2"/>
  <text x="287" y="225" text-anchor="middle" font-family="sans-serif" font-size="11.5" font-weight="700" fill="#ffffff">共通の「記憶 ＆ 取材データベース」（Antigravity ローカル運行司令塔）</text>
  <text x="82" y="254" font-family="sans-serif" font-size="10.5" fill="#1e293b">• $SPOT_COUNTスポット台帳($CATEGORY_COUNTジャンル)＆90日クールダウン</text>
  <text x="82" y="272" font-family="sans-serif" font-size="10.5" fill="#1e293b">• 取材ドシエ$DOSSIER_COUNT件・水彩画$ART_COUNT枚・防災地図$MAP_COUNT組</text>
  <text x="82" y="289" font-family="sans-serif" font-size="10.5" fill="#1e293b">• 防災ノート記憶・28日話題履歴・90日専門家用語履歴・週間編集プラン</text>

  <!-- Arrow to Static Portal -->
  <line x1="510" y1="252" x2="548" y2="252" stroke="#0891b2" stroke-width="2.5" marker-end="url(#arr1c)"/>

  <!-- Static Portal -->
  <rect x="552" y="206" width="286" height="92" rx="12" fill="#ffffff" stroke="#1b5e3c" stroke-width="2.2"/>
  <rect x="552" y="206" width="286" height="28" rx="12" fill="#1b5e3c"/>
  <text x="695" y="225" text-anchor="middle" font-family="sans-serif" font-size="11.5" font-weight="700" fill="#ffffff">GitHub Pages 公開ポータル一式</text>
  <text x="570" y="254" font-family="sans-serif" font-size="10.5" fill="#124028">• 最新回同期プレーヤー ＆ シンプル聴取</text>
  <text x="570" y="272" font-family="sans-serif" font-size="10.5" fill="#124028">• 取材手帳・カレンダー・手書き防災ノート</text>
  <text x="570" y="289" font-family="sans-serif" font-size="10.5" fill="#124028">• 出演者9人紹介・OGP付きSNSシェア</text>

  <!-- Feedback arc -->
  <path d="M 64 252 L 10 252 L 10 109 L 18 109" fill="none" stroke="#0891b2" stroke-width="2" stroke-dasharray="5,4" marker-end="url(#arr1c)"/>
</svg>
""")

SVG_DIAGRAM_2 = Template("""
<svg viewBox="0 0 860 330" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="リアルタイム情報・127スポット台帳・重複ガード合流図">
  <defs>
    <marker id="arr2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#1b5e3c"/>
    </marker>
  </defs>
  <rect width="860" height="330" rx="14" fill="#f8fafc"/>
  <text x="430" y="28" text-anchor="middle" font-family="sans-serif" font-size="15" font-weight="800" fill="#0f172a">図解②：台本を書く前に合流する「ライブ情報・$SPOT_COUNTスポット台帳・長期記憶」</text>

  <!-- Left: Live APIs & Calendar -->
  <rect x="20" y="48" width="252" height="258" rx="12" fill="#ffffff" stroke="#0284c7" stroke-width="2"/>
  <rect x="20" y="48" width="252" height="30" rx="12" fill="#0284c7"/>
  <text x="146" y="68" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="700" fill="#ffffff">ライブ情報収集係 ＆ 祝日判定</text>

  <rect x="32" y="88" width="228" height="62" rx="8" fill="#f0f9ff" stroke="#bae6fd"/>
  <text x="42" y="106" font-family="sans-serif" font-size="11" font-weight="700" fill="#0369a1">Open-Meteo API（天気）</text>
  <text x="42" y="122" font-family="sans-serif" font-size="10" fill="#334155">小平市座標 (35.7285, 139.4775)</text>
  <text x="42" y="138" font-family="sans-serif" font-size="10" fill="#334155">寒暖差9℃+/乾燥45%以下で注意喚起</text>

  <rect x="32" y="159" width="228" height="72" rx="8" fill="#fef2f2" stroke="#fecaca"/>
  <text x="42" y="177" font-family="sans-serif" font-size="11" font-weight="700" fill="#b91c1c">P2PQuake API v2（小平優先地震）</text>
  <text x="42" y="193" font-family="sans-serif" font-size="10" fill="#334155">小平観測(震度不問)＋他地域震度4+/津波</text>
  <text x="42" y="208" font-family="sans-serif" font-size="10" fill="#334155">同一地震の速報重複を詳細報に自動統合</text>
  <text x="42" y="223" font-family="sans-serif" font-size="9.5" font-weight="700" fill="#991b1b">関東4+/全国5弱+ → 緊急特集(+4分)</text>

  <rect x="32" y="240" width="228" height="54" rx="8" fill="#fffbeb" stroke="#fde68a"/>
  <text x="42" y="258" font-family="sans-serif" font-size="11" font-weight="700" fill="#b45309">jpholiday ＆ 記念日＆イベント台帳</text>
  <text x="42" y="274" font-family="sans-serif" font-size="10" fill="#334155">土日祝を15分拡大版へ自動切替</text>
  <text x="42" y="288" font-family="sans-serif" font-size="10" fill="#334155">カウントダウン＆明日の予告も自動生成</text>

  <!-- Center: Orchestration Guard -->
  <rect x="314" y="82" width="232" height="190" rx="14" fill="#ffffff" stroke="#1b5e3c" stroke-width="2.5"/>
  <rect x="314" y="82" width="232" height="32" rx="14" fill="#1b5e3c"/>
  <text x="430" y="103" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="700" fill="#ffffff">番組編成・重複ガード司令塔</text>
  <text x="430" y="135" text-anchor="middle" font-family="sans-serif" font-size="11" font-weight="700" fill="#124028">放送尺・文字数枠を決定</text>
  <text x="430" y="152" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#475569">平日約10分(約3,200字) / 土日祝15分</text>
  <text x="430" y="167" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#475569">緊急・記念日拡張(上限21分まで)</text>
  <line x1="334" y1="181" x2="526" y2="181" stroke="#e2e8f0" stroke-width="1.5"/>
  <text x="430" y="201" text-anchor="middle" font-family="sans-serif" font-size="11" font-weight="700" fill="#124028">3層クールダウン自動ガード</text>
  <text x="430" y="219" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#334155">• 小平の日常ネタ：直近28日間回避</text>
  <text x="430" y="236" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#334155">• 専門家キーワード：過去90日間回避</text>
  <text x="430" y="253" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="700" fill="#166534">• $SPOT_COUNTスポット台帳：90日再登場回避</text>

  <line x1="272" y1="177" x2="310" y2="177" stroke="#1b5e3c" stroke-width="2" marker-end="url(#arr2)"/>

  <!-- Right: Catalog, Plans, Memory -->
  <rect x="588" y="48" width="252" height="258" rx="12" fill="#ffffff" stroke="#7c3aed" stroke-width="2"/>
  <rect x="588" y="48" width="252" height="30" rx="12" fill="#7c3aed"/>
  <text x="714" y="68" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="700" fill="#ffffff">台帳・編集プラン・長期記憶</text>

  <rect x="600" y="88" width="228" height="64" rx="8" fill="#fdf2f8" stroke="#fbcfe8"/>
  <text x="610" y="106" font-family="sans-serif" font-size="11" font-weight="700" fill="#9d174d">小平$SPOT_COUNTスポット台帳($CATEGORY_COUNTジャンル)</text>
  <text x="610" y="122" font-family="sans-serif" font-size="10" fill="#334155">社寺・農園・浄水・変電・工場・カフェ等</text>
  <text x="610" y="138" font-family="sans-serif" font-size="10" fill="#334155">季節適合×エリア均等で新鮮候補を抽出</text>

  <rect x="600" y="161" width="228" height="62" rx="8" fill="#f5f3ff" stroke="#ddd6fe"/>
  <text x="610" y="179" font-family="sans-serif" font-size="11" font-weight="700" fill="#5b21b6">事前編成カレンダー ＆ 週間プラン</text>
  <text x="610" y="195" font-family="sans-serif" font-size="10" fill="#334155">固定リクエスト最優先(編集長も上書き不可)</text>
  <text x="610" y="211" font-family="sans-serif" font-size="10" fill="#334155">2週間先行リサーチの週間テーマ軸</text>

  <rect x="600" y="232" width="228" height="62" rx="8" fill="#f0fdf4" stroke="#bbf7d0"/>
  <text x="610" y="250" font-family="sans-serif" font-size="11" font-weight="700" fill="#166534">防災ノート記憶 ＆ 放送済み履歴</text>
  <text x="610" y="266" font-family="sans-serif" font-size="10" fill="#334155">累計$KNOWLEDGE_COUNT日分の学びと街の発見</text>
  <text x="610" y="282" font-family="sans-serif" font-size="10" fill="#334155">「前に覚えたあれ！」の連続成長ストーリー</text>

  <line x1="588" y1="177" x2="550" y2="177" stroke="#1b5e3c" stroke-width="2" marker-end="url(#arr2)"/>
</svg>
""")

SVG_DIAGRAM_3 = Template("""
<svg viewBox="0 0 860 285" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="毎日19時の2階層スポット巡回取材と一次ソース検証フロー">
  <defs>
    <marker id="arr3" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <rect width="860" height="285" rx="14" fill="#f8fafc"/>
  <text x="430" y="28" text-anchor="middle" font-family="sans-serif" font-size="15" font-weight="800" fill="#0f172a">図解③：毎晩19:00「2階層スポット巡回取材 ＆ 一次ソース検証ゲート」</text>

  <!-- Tiered Selection -->
  <rect x="20" y="52" width="186" height="190" rx="12" fill="#ffffff" stroke="#d97706" stroke-width="2"/>
  <rect x="20" y="52" width="186" height="30" rx="12" fill="#d97706"/>
  <text x="113" y="72" text-anchor="middle" font-family="sans-serif" font-size="11.5" font-weight="700" fill="#ffffff">① 毎晩19:00 対象選定</text>
  <rect x="32" y="92" width="162" height="58" rx="8" fill="#fffbeb" stroke="#fde68a"/>
  <text x="113" y="110" text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="800" fill="#92400e">高頻度グループ ($HIGH_COUNT件)</text>
  <text x="113" y="126" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#334155">毎日10件・約4〜5日周期</text>
  <text x="113" y="140" text-anchor="middle" font-family="sans-serif" font-size="9.5" fill="#78350f">店舗・文化施設・イベント系</text>
  <rect x="32" y="159" width="162" height="58" rx="8" fill="#f0f9ff" stroke="#bae6fd"/>
  <text x="113" y="177" text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="800" fill="#0369a1">低頻度グループ ($LOW_COUNT件)</text>
  <text x="113" y="193" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#334155">毎日5件・約16日周期</text>
  <text x="113" y="207" text-anchor="middle" font-family="sans-serif" font-size="9.5" fill="#475569">公園・史跡・インフラ拠点等</text>
  <text x="113" y="232" text-anchor="middle" font-family="sans-serif" font-size="9.5" font-weight="700" fill="#475569">直近2週間予定＆未取材を優先</text>

  <line x1="206" y1="147" x2="232" y2="147" stroke="#475569" stroke-width="2" marker-end="url(#arr3)"/>

  <!-- 2-Pass Verification -->
  <rect x="236" y="52" width="214" height="190" rx="12" fill="#ffffff" stroke="#0891b2" stroke-width="2"/>
  <rect x="236" y="52" width="214" height="30" rx="12" fill="#0891b2"/>
  <text x="343" y="72" text-anchor="middle" font-family="sans-serif" font-size="11.5" font-weight="700" fill="#ffffff">② 二段階・一次ソース検証</text>
  <rect x="248" y="92" width="190" height="44" rx="8" fill="#ecfeff"/>
  <text x="258" y="110" font-family="sans-serif" font-size="10" font-weight="700" fill="#0e7490">Pass 1：巡回リサーチ</text>
  <text x="258" y="126" font-family="sans-serif" font-size="9.8" fill="#334155">営業・休館・季節行事・新発見を確認</text>
  <rect x="248" y="143" width="190" height="44" rx="8" fill="#f0fdf4"/>
  <text x="258" y="161" font-family="sans-serif" font-size="10" font-weight="700" fill="#166534">Pass 2：一次発表だけで裏取り</text>
  <text x="258" y="177" font-family="sans-serif" font-size="9.8" fill="#334155">市役所・施設公式・公式SNSに限定</text>
  <rect x="248" y="194" width="190" height="38" rx="8" fill="#fef2f2" stroke="#fecaca"/>
  <text x="343" y="211" text-anchor="middle" font-family="sans-serif" font-size="9.8" font-weight="700" fill="#b91c1c">低信頼まとめブログを自動遮断</text>
  <text x="343" y="225" text-anchor="middle" font-family="sans-serif" font-size="9.5" fill="#991b1b">未確認の噂は隔離し放送禁止管理</text>

  <line x1="450" y1="115" x2="478" y2="95" stroke="#475569" stroke-width="2" marker-end="url(#arr3)"/>
  <line x1="450" y1="180" x2="478" y2="198" stroke="#475569" stroke-width="2" marker-end="url(#arr3)"/>

  <!-- Branch A / B -->
  <rect x="482" y="52" width="166" height="86" rx="10" fill="#ffffff" stroke="#16a34a" stroke-width="2"/>
  <rect x="482" y="52" width="166" height="24" rx="10" fill="#16a34a"/>
  <text x="565" y="68" text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="700" fill="#ffffff">変化・新情報あり</text>
  <text x="494" y="94" font-family="sans-serif" font-size="9.8" fill="#1e293b">• 取材履歴へ新記事を追記</text>
  <text x="494" y="110" font-family="sans-serif" font-size="9.8" fill="#1e293b">• 読み物エッセイ・次期追跡</text>
  <text x="494" y="126" font-family="sans-serif" font-size="9.8" fill="#1e293b">• 関連スポットを双方向接続</text>

  <rect x="482" y="156" width="166" height="86" rx="10" fill="#ffffff" stroke="#64748b" stroke-width="2"/>
  <rect x="482" y="156" width="166" height="24" rx="10" fill="#64748b"/>
  <text x="565" y="172" text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="700" fill="#ffffff">変化なし（安定運営）</text>
  <text x="494" y="198" font-family="sans-serif" font-size="9.8" fill="#1e293b">• 確認チェックイン記録</text>
  <text x="494" y="214" font-family="sans-serif" font-size="9.8" fill="#1e293b">• 最終確認日だけを更新</text>
  <text x="494" y="230" font-family="sans-serif" font-size="9.8" fill="#475569">→ 重複記事ゼロで鮮度維持</text>

  <line x1="648" y1="95" x2="674" y2="128" stroke="#475569" stroke-width="2" marker-end="url(#arr3)"/>
  <line x1="648" y1="198" x2="674" y2="165" stroke="#475569" stroke-width="2" marker-end="url(#arr3)"/>

  <!-- Output Dossier & Radio Feed -->
  <rect x="678" y="52" width="162" height="190" rx="12" fill="#ffffff" stroke="#1b5e3c" stroke-width="2.2"/>
  <rect x="678" y="52" width="162" height="30" rx="12" fill="#1b5e3c"/>
  <text x="759" y="72" text-anchor="middle" font-family="sans-serif" font-size="11.5" font-weight="700" fill="#ffffff">③ 蓄積 ＆ 番組還流</text>
  <rect x="690" y="94" width="138" height="48" rx="8" fill="#e7f4ec"/>
  <text x="759" y="114" text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="800" fill="#124028">小平スポット取材手帳</text>
  <text x="759" y="131" text-anchor="middle" font-family="sans-serif" font-size="9.8" fill="#1b5e3c">現在 $DOSSIER_COUNT 記事公開</text>
  <text x="692" y="164" font-family="sans-serif" font-size="9.8" fill="#334155">• 過去放送回と自動リンク</text>
  <text x="692" y="182" font-family="sans-serif" font-size="9.8" fill="#334155">• 複数回取材の蓄積から</text>
  <text x="700" y="196" font-family="sans-serif" font-size="9.8" font-weight="700" fill="#166534">長期特集の種を自動検出</text>
  <text x="692" y="216" font-family="sans-serif" font-size="9.8" fill="#334155">• 毎朝の台本取材材料へ供給</text>

  <text x="430" y="268" text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="700" fill="#0e7490">延べ $PATROL_COUNT 回の一次情報チェックが蓄積され、放送日の朝だけでなく普段から小平の変化を見守る仕組み</text>
</svg>
""")

SVG_DIAGRAM_4 = """
<svg viewBox="0 0 860 315" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="ローカルAntigravity制作ラインと3段階ハイブリッドAPI・厳格品質検査ゲート">
  <defs>
    <marker id="arr4" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <rect width="860" height="315" rx="14" fill="#f8fafc"/>
  <text x="430" y="28" text-anchor="middle" font-family="sans-serif" font-size="15" font-weight="800" fill="#0f172a">図解④：二刀流の台本制作ライン（通常ローカル運行 × バックアップ3段階API）</text>

  <!-- Main Lane: Local Antigravity -->
  <rect x="20" y="48" width="540" height="110" rx="12" fill="#ffffff" stroke="#0891b2" stroke-width="2.2"/>
  <rect x="20" y="48" width="540" height="28" rx="12" fill="#0891b2"/>
  <text x="290" y="67" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="700" fill="#ffffff">通常運行：Antigravity ローカル制作ライン（API課金ゼロで調査〜校閲）</text>

  <rect x="34" y="88" width="154" height="58" rx="8" fill="#ecfeff" stroke="#a5f3fc"/>
  <text x="111" y="108" text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="800" fill="#0e7490">1. 最新一次情報リサーチ</text>
  <text x="111" y="124" text-anchor="middle" font-family="sans-serif" font-size="9.5" fill="#334155">開催年・休館日・振替休館を</text>
  <text x="111" y="137" text-anchor="middle" font-family="sans-serif" font-size="9.5" fill="#334155">Web検索で一次確認</text>

  <line x1="188" y1="117" x2="208" y2="117" stroke="#475569" stroke-width="2" marker-end="url(#arr4)"/>

  <rect x="212" y="88" width="154" height="58" rx="8" fill="#f0f9ff" stroke="#bae6fd"/>
  <text x="289" y="108" text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="800" fill="#0369a1">2. 掛け合いJSON台本執筆</text>
  <text x="289" y="124" text-anchor="middle" font-family="sans-serif" font-size="9.5" fill="#334155">表示用 text と読み上げ用</text>
  <text x="289" y="137" text-anchor="middle" font-family="sans-serif" font-size="9.5" fill="#334155">tts_text・演技指示を分離</text>

  <line x1="366" y1="117" x2="386" y2="117" stroke="#475569" stroke-width="2" marker-end="url(#arr4)"/>

  <rect x="390" y="88" width="154" height="58" rx="8" fill="#fffbeb" stroke="#fde68a"/>
  <text x="467" y="108" text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="800" fill="#92400e">3. 独立ファクトチェック</text>
  <text x="467" y="124" text-anchor="middle" font-family="sans-serif" font-size="9.5" fill="#334155">年号・数値・URLを再照合</text>
  <text x="467" y="137" text-anchor="middle" font-family="sans-serif" font-size="9.5" fill="#334155">小春のボケ演出は保護</text>

  <!-- Backup Lane: Cloud 3-Phase API -->
  <rect x="20" y="176" width="540" height="114" rx="12" fill="#ffffff" stroke="#7c3aed" stroke-width="2" stroke-dasharray="6,4"/>
  <rect x="20" y="176" width="540" height="28" rx="12" fill="#7c3aed"/>
  <text x="290" y="195" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="700" fill="#ffffff">手動・バックアップ経路：3段階ハイブリッドAIパイプライン（API実行）</text>

  <rect x="34" y="216" width="154" height="60" rx="8" fill="#f5f3ff" stroke="#ddd6fe"/>
  <text x="111" y="236" text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="800" fill="#5b21b6">Phase A：調査</text>
  <text x="111" y="252" text-anchor="middle" font-family="sans-serif" font-size="9.8" fill="#1e293b">Gemini 4 Hydrogen</text>
  <text x="111" y="266" text-anchor="middle" font-family="sans-serif" font-size="9.3" fill="#475569">+ Google Search Grounding</text>

  <line x1="188" y1="246" x2="208" y2="246" stroke="#475569" stroke-width="2" marker-end="url(#arr4)"/>

  <rect x="212" y="216" width="154" height="60" rx="8" fill="#ecfeff" stroke="#a5f3fc"/>
  <text x="289" y="236" text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="800" fill="#0e7490">Phase B：執筆</text>
  <text x="289" y="252" text-anchor="middle" font-family="sans-serif" font-size="9.8" fill="#1e293b">Gemini 4 Neon</text>
  <text x="289" y="266" text-anchor="middle" font-family="sans-serif" font-size="9.3" fill="#475569">JSON構造化出力</text>

  <line x1="366" y1="246" x2="386" y2="246" stroke="#475569" stroke-width="2" marker-end="url(#arr4)"/>

  <rect x="390" y="216" width="154" height="60" rx="8" fill="#fffbeb" stroke="#fde68a"/>
  <text x="467" y="236" text-anchor="middle" font-family="sans-serif" font-size="10.5" font-weight="800" fill="#92400e">Phase C：校閲パッチ</text>
  <text x="467" y="252" text-anchor="middle" font-family="sans-serif" font-size="9.8" fill="#1e293b">Gemini 4 Hydrogen</text>
  <text x="467" y="266" text-anchor="middle" font-family="sans-serif" font-size="9.3" fill="#475569">問題行だけ外科的修正</text>

  <!-- Converge to Quality Gate -->
  <line x1="560" y1="104" x2="594" y2="148" stroke="#475569" stroke-width="2" marker-end="url(#arr4)"/>
  <line x1="560" y1="232" x2="594" y2="190" stroke="#475569" stroke-width="2" marker-end="url(#arr4)"/>

  <rect x="598" y="64" width="242" height="212" rx="12" fill="#ffffff" stroke="#1b5e3c" stroke-width="2.4"/>
  <rect x="598" y="64" width="242" height="32" rx="12" fill="#1b5e3c"/>
  <text x="719" y="85" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="700" fill="#ffffff">厳格品質バリデーションゲート</text>
  <text x="614" y="116" font-family="sans-serif" font-size="10.2" fill="#1e293b">✓ コーナー構成・必須項目チェック</text>
  <text x="614" y="136" font-family="sans-serif" font-size="10.2" fill="#1e293b">✓ 規定文字数枠(平日/15分/拡張)</text>
  <text x="614" y="156" font-family="sans-serif" font-size="10.2" font-weight="700" fill="#166534">✓ 漢字比率10%以上ガード</text>
  <text x="624" y="172" font-family="sans-serif" font-size="9.2" fill="#475569">(全文ひらがな化の抑揚崩れを防止)</text>
  <text x="614" y="192" font-family="sans-serif" font-size="10.2" fill="#1e293b">✓ 感情タグ20個以上・ト書きゼロ</text>
  <text x="614" y="212" font-family="sans-serif" font-size="10.2" fill="#1e293b">✓ 参考リンク全件HTTPS確認</text>
  <text x="614" y="232" font-family="sans-serif" font-size="10.2" fill="#1e293b">✓ 90日スポット重複警告チェック</text>
  <rect x="614" y="244" width="210" height="22" rx="6" fill="#e7f4ec"/>
  <text x="719" y="259" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="800" fill="#1b5e3c">合格 → 日別放送台本データ確定</text>
</svg>
"""

SVG_DIAGRAM_5 = """
<svg viewBox="0 0 860 328" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="flexティア対応TTS・数式BGM・0.16秒先読みダッキング・-16 LUFS音響合成回路">
  <defs>
    <marker id="arr5" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#334155"/>
    </marker>
  </defs>
  <rect width="860" height="328" rx="14" fill="#f8fafc"/>
  <text x="430" y="28" text-anchor="middle" font-family="sans-serif" font-size="15" font-weight="800" fill="#0f172a">図解⑤：コスト最適化＆高信頼「3トラック音響合成・先読みダッキング・-16 LUFS仕上げ」</text>

  <!-- Track 1: Speech -->
  <rect x="20" y="48" width="292" height="96" rx="10" fill="#fff1f2" stroke="#e11d48" stroke-width="1.9"/>
  <text x="34" y="70" font-family="sans-serif" font-size="12" font-weight="800" fill="#be123c">トラック1：会話音声（Gemini 3.8 Flash TTS）</text>
  <text x="34" y="89" font-family="sans-serif" font-size="10" fill="#334155">• flex ティア優先（低コスト）→ standard 自動切替</text>
  <text x="34" y="106" font-family="sans-serif" font-size="10" fill="#334155">• 失敗時はブロック自動分割＆再結合（Adaptive Split）</text>
  <text x="34" y="123" font-family="sans-serif" font-size="10" fill="#334155">• SHA-256 音声キャッシュ・RMS -20 dBFS・パン定位</text>

  <!-- Track 2: BGM -->
  <rect x="20" y="156" width="292" height="72" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.9"/>
  <text x="34" y="178" font-family="sans-serif" font-size="12" font-weight="800" fill="#1d4ed8">トラック2：数式BGM（BGMシンセサイザー）</text>
  <text x="34" y="197" font-family="sans-serif" font-size="10" fill="#334155">NumPy数式でエレキピアノ・パッド・ベースを自前生成</text>
  <text x="34" y="214" font-family="sans-serif" font-size="10" fill="#334155">4,200 Hz ローパスで声の周波数帯域をスッキリ確保</text>

  <!-- Track 3: Jingles -->
  <rect x="20" y="240" width="292" height="68" rx="10" fill="#fef3c7" stroke="#d97706" stroke-width="1.9"/>
  <text x="34" y="262" font-family="sans-serif" font-size="12" font-weight="800" fill="#b45309">トラック3：ジングル（4種・全曲著作権フリー）</text>
  <text x="34" y="281" font-family="sans-serif" font-size="10" fill="#334155">OP / コーナー切替 / ゲスト登場 / ED テーマ</text>
  <text x="34" y="296" font-family="sans-serif" font-size="10" fill="#334155">ベル音＋マルチタップ・ステレオリバーブで演出</text>

  <!-- Ducking Envelope Box -->
  <rect x="352" y="96" width="224" height="156" rx="12" fill="#ffffff" stroke="#0891b2" stroke-width="2"/>
  <rect x="352" y="96" width="224" height="28" rx="12" fill="#0891b2"/>
  <text x="464" y="115" text-anchor="middle" font-family="sans-serif" font-size="11" font-weight="700" fill="#ffffff">0.16秒先読みサイドチェイン</text>
  <rect x="366" y="134" width="196" height="60" rx="6" fill="#0f172a"/>
  <path d="M 374 146 L 410 146 Q 424 146 432 178 L 498 178 Q 512 178 528 146 L 554 146" fill="none" stroke="#38bdf8" stroke-width="2.5"/>
  <rect x="430" y="138" width="70" height="14" rx="3" fill="#f43f5e" fill-opacity="0.38"/>
  <text x="465" y="149" text-anchor="middle" font-family="sans-serif" font-size="9" font-weight="700" fill="#fda4af">発話区間</text>
  <text x="392" y="161" text-anchor="middle" font-family="sans-serif" font-size="8" fill="#bae6fd">0.36</text>
  <text x="465" y="189" text-anchor="middle" font-family="sans-serif" font-size="8" fill="#7dd3fc">0.11 (0.16秒先読み減衰)</text>
  <text x="464" y="214" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#334155">話し出す0.16秒前からBGMを</text>
  <text x="464" y="230" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#334155">スッと下げ、話終わりに余韻復帰</text>

  <line x1="312" y1="96" x2="348" y2="144" stroke="#334155" stroke-width="2" marker-end="url(#arr5)"/>
  <line x1="312" y1="192" x2="348" y2="178" stroke="#334155" stroke-width="2" marker-end="url(#arr5)"/>
  <line x1="312" y1="274" x2="348" y2="216" stroke="#334155" stroke-width="2" marker-end="url(#arr5)"/>

  <!-- Mastering Output -->
  <line x1="576" y1="174" x2="604" y2="174" stroke="#334155" stroke-width="2" marker-end="url(#arr5)"/>
  <rect x="608" y="72" width="232" height="204" rx="12" fill="#ffffff" stroke="#1b5e3c" stroke-width="2.2"/>
  <rect x="608" y="72" width="232" height="30" rx="12" fill="#1b5e3c"/>
  <text x="724" y="92" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="700" fill="#ffffff">FFmpeg 放送規格マスタリング</text>
  <text x="622" y="124" font-family="sans-serif" font-size="11" font-weight="700" fill="#124028">1. 70 Hz ハイパスフィルタ</text>
  <text x="632" y="140" font-family="sans-serif" font-size="10" fill="#475569">不要な超低域ノイズ・こもり除去</text>
  <text x="622" y="164" font-family="sans-serif" font-size="11" font-weight="700" fill="#124028">2. loudnorm (-16 LUFS)</text>
  <text x="632" y="180" font-family="sans-serif" font-size="10" fill="#475569">ポッドキャスト世界標準の音量へ</text>
  <text x="622" y="202" font-family="sans-serif" font-size="10" font-weight="700" fill="#0e7490">3. ハードウォッチドッグ＆安全置換</text>
  <rect x="622" y="216" width="204" height="46" rx="8" fill="#e7f4ec"/>
  <text x="724" y="236" text-anchor="middle" font-family="sans-serif" font-size="11" font-weight="800" fill="#1b5e3c">112 kbps ステレオ MP3</text>
  <text x="724" y="252" text-anchor="middle" font-family="sans-serif" font-size="10" fill="#124028">＋ 秒数タイムライン台帳を同時出力</text>
</svg>
"""

SVG_DIAGRAM_6 = Template("""
<svg viewBox="0 0 860 318" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="実写3枚参照AIイラスト5軸QCと512px Retina XYZタイル防災地図生成図">
  <defs>
    <marker id="arr6" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <rect width="860" height="318" rx="14" fill="#f8fafc"/>
  <text x="430" y="28" text-anchor="middle" font-family="sans-serif" font-size="15" font-weight="800" fill="#0f172a">図解⑥：小平の街を正確に描く「実写アンカーAIイラスト ＆ 独自防災地図レンダリング」</text>

  <!-- Left Half: Photo-Anchored Illustration Pipeline -->
  <rect x="20" y="46" width="420" height="252" rx="12" fill="#ffffff" stroke="#e11d48" stroke-width="2"/>
  <rect x="20" y="46" width="420" height="30" rx="12" fill="#e11d48"/>
  <text x="230" y="66" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="700" fill="#ffffff">実写アンカー方式：週次季節バナー ＆ 水彩スポット画</text>

  <!-- 3 strict references -->
  <rect x="34" y="88" width="128" height="44" rx="7" fill="#fff1f2" stroke="#fecdd3"/>
  <text x="98" y="106" text-anchor="middle" font-family="sans-serif" font-size="9.8" font-weight="700" fill="#9f1239">① 9人基準参照シート</text>
  <text x="98" y="121" text-anchor="middle" font-family="sans-serif" font-size="9" fill="#475569">顔立ち・身長比を固定</text>

  <rect x="34" y="140" width="128" height="44" rx="7" fill="#f0f9ff" stroke="#bae6fd"/>
  <text x="98" y="158" text-anchor="middle" font-family="sans-serif" font-size="9.8" font-weight="700" fill="#0369a1">② 実写・引き写真</text>
  <text x="98" y="173" text-anchor="middle" font-family="sans-serif" font-size="9" fill="#475569">全景・屋根・配置根拠</text>

  <rect x="34" y="192" width="128" height="44" rx="7" fill="#f0fdf4" stroke="#bbf7d0"/>
  <text x="98" y="210" text-anchor="middle" font-family="sans-serif" font-size="9.8" font-weight="700" fill="#166534">③ 実写・寄り写真</text>
  <text x="98" y="225" text-anchor="middle" font-family="sans-serif" font-size="9" fill="#475569">質感・細部の裏付け</text>

  <line x1="162" y1="162" x2="186" y2="162" stroke="#475569" stroke-width="2" marker-end="url(#arr6)"/>

  <rect x="190" y="96" width="110" height="132" rx="9" fill="#fdf2f8" stroke="#f9a8d4"/>
  <text x="245" y="120" text-anchor="middle" font-family="sans-serif" font-size="10.2" font-weight="800" fill="#9d174d">完全直列生成</text>
  <text x="245" y="140" text-anchor="middle" font-family="sans-serif" font-size="9.2" fill="#334155">12か月季節衣装</text>
  <text x="245" y="156" text-anchor="middle" font-family="sans-serif" font-size="9.2" fill="#334155">A/B/C 3案制作</text>
  <text x="245" y="172" text-anchor="middle" font-family="sans-serif" font-size="9.2" fill="#334155">18秒間隔で保護</text>
  <text x="245" y="192" text-anchor="middle" font-family="sans-serif" font-size="9" font-weight="700" fill="#be123c">文字化けゼロ徹底</text>
  <text x="245" y="207" text-anchor="middle" font-family="sans-serif" font-size="8.8" fill="#475569">(看板を無地・色面化)</text>

  <line x1="300" y1="162" x2="318" y2="162" stroke="#475569" stroke-width="2" marker-end="url(#arr6)"/>

  <rect x="322" y="88" width="106" height="148" rx="9" fill="#fffbeb" stroke="#fde68a"/>
  <text x="375" y="108" text-anchor="middle" font-family="sans-serif" font-size="10.2" font-weight="800" fill="#92400e">5軸目視QC</text>
  <text x="331" y="128" font-family="sans-serif" font-size="9.1" fill="#1e293b">1. 建築再現度</text>
  <text x="331" y="145" font-family="sans-serif" font-size="9.1" fill="#1e293b">2. 実寸スケール</text>
  <text x="331" y="162" font-family="sans-serif" font-size="9.1" fill="#1e293b">3. 人物同一性</text>
  <text x="331" y="179" font-family="sans-serif" font-size="9.1" fill="#1e293b">4. 季節・開館</text>
  <text x="331" y="196" font-family="sans-serif" font-size="9.1" fill="#1e293b">5. 文字崩れゼロ</text>
  <rect x="330" y="206" width="90" height="22" rx="5" fill="#fef3c7"/>
  <text x="375" y="221" text-anchor="middle" font-family="sans-serif" font-size="8.8" font-weight="800" fill="#b45309">最高評価を採用</text>

  <rect x="34" y="248" width="394" height="36" rx="8" fill="#fdf2f8"/>
  <text x="231" y="270" text-anchor="middle" font-family="sans-serif" font-size="9.8" font-weight="700" fill="#9d174d">週次季節バナー $BANNER_COUNT週アーカイブ ＋ 手描き水彩スポット画 $ART_COUNT枚</text>

  <!-- Right Half: XYZ Tile Map Renderer -->
  <rect x="458" y="46" width="382" height="252" rx="12" fill="#ffffff" stroke="#1b5e3c" stroke-width="2"/>
  <rect x="458" y="46" width="382" height="30" rx="12" fill="#1b5e3c"/>
  <text x="649" y="66" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="700" fill="#ffffff">独自防災タウンマップ 2段階ロケーター地図</text>

  <!-- Tile Grid Illustration -->
  <rect x="476" y="92" width="108" height="108" rx="8" fill="#e7f4ec" stroke="#1b5e3c" stroke-width="1.5"/>
  <line x1="512" y1="92" x2="512" y2="200" stroke="#86efac" stroke-width="1.5"/>
  <line x1="548" y1="92" x2="548" y2="200" stroke="#86efac" stroke-width="1.5"/>
  <line x1="476" y1="128" x2="584" y2="128" stroke="#86efac" stroke-width="1.5"/>
  <line x1="476" y1="164" x2="584" y2="164" stroke="#86efac" stroke-width="1.5"/>
  <circle cx="530" cy="146" r="16" fill="#dc2626" fill-opacity="0.22" stroke="#dc2626" stroke-width="1.8"/>
  <circle cx="530" cy="146" r="4.5" fill="#dc2626"/>
  <text x="530" y="218" text-anchor="middle" font-family="sans-serif" font-size="9.5" font-weight="700" fill="#124028">512px Retina</text>
  <text x="530" y="232" text-anchor="middle" font-family="sans-serif" font-size="9" fill="#475569">XYZタイル精密結合</text>

  <line x1="584" y1="146" x2="610" y2="146" stroke="#475569" stroke-width="2" marker-end="url(#arr6)"/>

  <!-- 2 Output Map Cards -->
  <rect x="614" y="88" width="210" height="68" rx="9" fill="#f0fdf4" stroke="#86efac"/>
  <text x="626" y="108" font-family="sans-serif" font-size="10.5" font-weight="800" fill="#166534">広域マップ（zoom 14）</text>
  <text x="626" y="125" font-family="sans-serif" font-size="9.5" fill="#334155">出力 768×512 PNG・500m縮尺バー</text>
  <text x="626" y="142" font-family="sans-serif" font-size="9.2" fill="#475569">小平市全体での駅・位置関係を一目把握</text>

  <rect x="614" y="166" width="210" height="68" rx="9" fill="#ecfeff" stroke="#67e8f9"/>
  <text x="626" y="186" font-family="sans-serif" font-size="10.5" font-weight="800" fill="#0e7490">詳細マップ（zoom 17）</text>
  <text x="626" y="203" font-family="sans-serif" font-size="9.5" fill="#334155">出力 864×576 PNG・100m縮尺バー</text>
  <text x="626" y="220" font-family="sans-serif" font-size="9.2" fill="#475569">2倍スーパーサンプリング鮮明ピン描画</text>

  <rect x="476" y="248" width="348" height="36" rx="8" fill="#e7f4ec"/>
  <text x="650" y="270" text-anchor="middle" font-family="sans-serif" font-size="9.8" font-weight="700" fill="#124028">WGS84→Webメルカトル座標変換で $MAP_COUNT スポット全件マップ化</text>
</svg>
""")

SVG_DIAGRAM_7 = Template("""
<svg viewBox="0 0 860 280" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="ローカル自動運行からGitHub Pages公開・多機能ポータル配信フロー図">
  <defs>
    <marker id="arr7" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#1b5e3c"/>
    </marker>
  </defs>
  <rect width="860" height="280" rx="14" fill="#f8fafc"/>
  <text x="430" y="28" text-anchor="middle" font-family="sans-serif" font-size="15" font-weight="800" fill="#0f172a">図解⑦：ハイブリッド自動配信 ＆ サーバー不要の多機能リスナーポータル</text>

  <!-- Step 1: Local Antigravity -->
  <rect x="20" y="50" width="234" height="162" rx="12" fill="#ffffff" stroke="#0891b2" stroke-width="2"/>
  <rect x="20" y="50" width="234" height="30" rx="12" fill="#0891b2"/>
  <text x="137" y="70" text-anchor="middle" font-family="sans-serif" font-size="11.5" font-weight="700" fill="#ffffff">① Antigravity 定時自動運行</text>
  <text x="34" y="102" font-family="sans-serif" font-size="10.2" font-weight="700" fill="#0e7490">• 毎朝：放送制作・TTS・サイト更新</text>
  <text x="34" y="122" font-family="sans-serif" font-size="10.2" font-weight="700" fill="#0e7490">• 毎晩19時：15スポット巡回取材</text>
  <text x="34" y="142" font-family="sans-serif" font-size="10.2" font-weight="700" fill="#0e7490">• 毎週：編集長編成 ＆ 季節バナー</text>
  <rect x="34" y="156" width="206" height="44" rx="8" fill="#ecfeff"/>
  <text x="137" y="175" text-anchor="middle" font-family="sans-serif" font-size="9.8" font-weight="700" fill="#155e75">静的ポータル生成エンジンが</text>
  <text x="137" y="191" text-anchor="middle" font-family="sans-serif" font-size="9.5" fill="#334155">JSON埋め込みHTMLを一括出力</text>

  <line x1="254" y1="131" x2="282" y2="131" stroke="#1b5e3c" stroke-width="2" marker-end="url(#arr7)"/>

  <!-- Step 2: GitHub Pages CI/CD -->
  <rect x="286" y="50" width="228" height="162" rx="12" fill="#ffffff" stroke="#334155" stroke-width="2"/>
  <rect x="286" y="50" width="228" height="30" rx="12" fill="#334155"/>
  <text x="400" y="70" text-anchor="middle" font-family="sans-serif" font-size="11.5" font-weight="700" fill="#ffffff">② GitHub ＆ Pages 自動公開</text>
  <text x="300" y="102" font-family="sans-serif" font-size="10.2" font-weight="700" fill="#0f172a">公開フォルダ更新を検知し即公開</text>
  <text x="300" y="120" font-family="sans-serif" font-size="9.8" fill="#475569">(GitHub Pages 自動公開ワークフロー)</text>
  <rect x="300" y="132" width="200" height="34" rx="6" fill="#f1f5f9"/>
  <text x="400" y="153" text-anchor="middle" font-family="sans-serif" font-size="9.5" font-weight="700" fill="#334155">APIキーは Secrets で暗号保護</text>
  <rect x="300" y="172" width="200" height="30" rx="6" fill="#fffbeb" stroke="#fde68a"/>
  <text x="400" y="191" text-anchor="middle" font-family="sans-serif" font-size="9.3" font-weight="700" fill="#92400e">クラウド定時cronは停止・手動予備化</text>

  <line x1="514" y1="131" x2="542" y2="131" stroke="#1b5e3c" stroke-width="2" marker-end="url(#arr7)"/>

  <!-- Step 3: Multi-page Portal -->
  <rect x="546" y="50" width="294" height="162" rx="12" fill="#ffffff" stroke="#1b5e3c" stroke-width="2.2"/>
  <rect x="546" y="50" width="294" height="30" rx="12" fill="#1b5e3c"/>
  <text x="693" y="70" text-anchor="middle" font-family="sans-serif" font-size="11.5" font-weight="700" fill="#ffffff">③ リスナーに届く多機能ポータル</text>
  <text x="562" y="101" font-family="sans-serif" font-size="10" fill="#1e293b">• 最新回プレーヤー（同期字幕＆タップシーク）</text>
  <text x="562" y="119" font-family="sans-serif" font-size="10" fill="#1e293b">• シンプル聴取ページ（日替わり切替・軽快UI）</text>
  <text x="562" y="137" font-family="sans-serif" font-size="10" fill="#1e293b">• 小平スポット取材手帳（$DOSSIER_COUNT 単独記事）</text>
  <text x="562" y="155" font-family="sans-serif" font-size="10" fill="#1e293b">• 放送カレンダー・過去回検索・出演者9人</text>
  <text x="562" y="173" font-family="sans-serif" font-size="10" fill="#1e293b">• 手書き風・防災ノート（罫線同期デザイン）</text>
  <text x="562" y="191" font-family="sans-serif" font-size="10" font-weight="700" fill="#166534">• OGP付きSNSシェア（LINE・X・OS共有）</text>

  <!-- Bottom note strip -->
  <rect x="44" y="230" width="772" height="32" rx="16" fill="#e7f4ec" stroke="#86efac" stroke-width="1.5"/>
  <text x="430" y="251" text-anchor="middle" font-family="sans-serif" font-size="10.8" font-weight="700" fill="#124028">HTML内にJSONデータを丸ごと埋め込むため、CORS制限を回避してネット公開でもPC直開き（オフライン）でもそのまま同期動作！</text>
</svg>
""")

TECH_HTML_TEMPLATE = Template("""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>番組のしくみ・技術解説 | 毎朝7時！こだいら防災＆まちラジオ</title>
  <style>
$COMMON_CSS
$TECH_CSS
  </style>
</head>
<body>
  <header>
    <div class="header-inner">
      $NAV_HTML
    </div>
  </header>

  <main class="container single">
    <div class="card tech-hero">
      <span class="tech-hero-badge">SPECIAL TECHNICAL GUIDE ＋ ネオンさん特別解説対談（最新版）</span>
      <h2>小春・平蔵・AIオーケストレーター ネオンさんが語る「こだいら防災＆まちラジオ」の最新アーキテクチャ</h2>
      <p>
        毎朝7時のラジオ放送に加え、毎晩19時の一次ソース巡回取材、実写アンカーの季節バナー＆水彩イラスト、独自防災タウンマップ地図、SNSシェアまで――。
        開局初期から大きく進化した番組の裏側を、<strong>特別解説対談（読み上げ原稿つき）</strong>と<strong>7枚の図解</strong>で、初めての方にもワクワクわかりやすく、技術的にも正確・具体的にご紹介します。
      </p>
      <div class="tech-stats-row" aria-label="番組の現在の稼働規模">
        <span class="tech-stat-pill is-forest">📻 累計放送 $EPISODE_COUNT 回</span>
        <span class="tech-stat-pill">📍 小平スポット台帳 $SPOT_COUNT か所（$CATEGORY_COUNT ジャンル）</span>
        <span class="tech-stat-pill is-amber">📝 一次取材レポート $DOSSIER_COUNT 件（延べ $PATROL_COUNT 回）</span>
        <span class="tech-stat-pill is-rose">🎨 水彩イラスト $ART_COUNT 枚</span>
        <span class="tech-stat-pill is-forest">🗺️ 防災広域・詳細地図 $MAP_COUNT 組</span>
        <span class="tech-stat-pill is-violet">🖼️ 週次季節バナー $BANNER_COUNT 週</span>
        <span class="tech-stat-pill">🎙️ 出演者自己紹介ボイス $CAST_INTRO_COUNT 人</span>
      </div>
    </div>

    <div class="card toc-card">
      <div class="toc-title">ページ内クイックジャンプ</div>
      <div class="toc-row">
        <a class="toc-pill is-audio" href="#audio-talk">🎧 特別解説対談（ネオンさん）</a>
        <a class="toc-pill is-demo" href="#tts-demo-lab">🧪 声の聴き比べ体験</a>
        <a class="toc-pill" href="#sec-1">1. 3サイクル全体像</a>
        <a class="toc-pill" href="#sec-2">2. API・127スポット台帳</a>
        <a class="toc-pill" href="#sec-3">3. 毎晩19時 巡回取材</a>
        <a class="toc-pill" href="#sec-4">4. 台本制作・二段階校閲</a>
        <a class="toc-pill" href="#sec-5">5. TTS・数式BGM・音響</a>
        <a class="toc-pill" href="#sec-6">6. 実写AIアート・防災地図</a>
        <a class="toc-pill" href="#sec-7">7. 多機能ポータル・自動配信</a>
      </div>
    </div>

    <!-- Embedded Roundtable Player -->
    <div class="card tech-player-wrap" id="audio-talk">
      <div class="section-head">
        <h2>🎧 特別対談音声：小春 × 平蔵 × AIオーケストレーター ネオンさん</h2>
        <span class="hint" id="tech-dur-hint">$TECH_DUR_HINT</span>
      </div>
      <div style="padding: 0.85rem 1rem; border-bottom: 1px solid var(--border); background:#f8fafc;">
        <div id="tech-audio-pending" class="audio-pending-banner is-info" style="display:none;">
          リニューアル版の特別対談音声は収録準備中です。下のチャプター目次と全編の読み上げ原稿は、このままお読みいただけます。
        </div>
        <audio id="tech-audio" preload="metadata"></audio>
        <div class="now-playing">
          <div class="now-chapter" id="tech-now-chapter">再生ボタンを押して特別対談をお聴きください</div>
          <div class="time-readout" id="tech-time-readout">00:00 / $TECH_DUR_FMT</div>
        </div>
        <input type="range" class="scrubber" id="tech-scrubber" min="0" max="1700" step="0.1" value="0" aria-label="技術解説対談 シークバー" />
        <div class="controls">
          <div class="btn-group">
            <button type="button" class="primary" id="tech-btn-play">▶ 対談を再生</button>
            <button type="button" id="tech-btn-back">-15s</button>
            <button type="button" id="tech-btn-fwd">+15s</button>
          </div>
          <div class="btn-group speed-group" id="tech-speed-group">
            <button type="button" data-rate="0.9">0.9x</button>
            <button type="button" data-rate="1" class="is-selected">1.0x</button>
            <button type="button" data-rate="1.15">1.15x</button>
            <button type="button" data-rate="1.25">1.25x</button>
          </div>
          <div class="btn-group">
            <button type="button" id="tech-btn-speed-cycle" class="speed-cycle-btn">1.0x</button>
            <button type="button" id="tech-btn-autoscroll" class="active-toggle">追従ON</button>
          </div>
        </div>
      </div>

      <details class="chapter-details" id="tech-chapter-details" open>
        <summary class="section-head chapter-summary">
          <h2>対談チャプター目次（タップで再生ジャンプ）</h2>
          <span class="hint">開閉</span>
        </summary>
        <div class="chapter-list" id="tech-chapter-list"></div>
      </details>

      <details class="chapter-details" id="tech-transcript-details" open>
        <summary class="section-head chapter-summary">
          <h2>同期対談台本（セリフをタップで音声ジャンプ）</h2>
          <span class="hint">開閉</span>
        </summary>
        <div class="tech-transcript-wrap" id="tech-transcript-body"></div>
      </details>
    </div>

    <!-- Chapter 1 -->
    <section class="card tech-chapter" id="sec-1">
      <div class="section-head">
        <h2>1. 全体像 ― 毎朝・毎晩・毎週まわる「AIオーケストレーション」</h2>
        <span class="hint">設計思想・3つの自動サイクル</span>
      </div>
      <div class="tech-body">
        <p>
          このラジオ番組は、人間のスタジオ収録ではなく、<strong>Python</strong> で組まれた制作システムが <strong>Antigravity</strong> のローカル自動運行司令塔と連携して動かしています。ただし、「1つのAIに『今日の小平のラジオを作って』と丸投げする」のではありません。役割ごとに得意なAIモデルや計算プログラムを指揮者のように束ねる<strong>「AIオーケストレーション」</strong>が土台です。
        </p>
        <div class="beginner-box">
          <strong>🔰 かみ砕きメモ：「AIオーケストレーション」ってなに？</strong>
          オーケストラにバイオリン・トランペット・打楽器それぞれの名手がいて、指揮者がタイミングを合わせて1つの交響曲を作るように、「調べるのが得意なAI」「おしゃべり台本を書くのが得意なAI」「ミスをチェックするAI」「声を出して演技するAI」「計算して音楽を鳴らすプログラム」「実写と並べてイラストを採点する仕組み」を組み合わせることで、1つのAIだけでは届かない正確さと温かさを生み出す考え方です。
        </div>
        <div class="tech-grid-3">
          <div class="tech-mini-card is-accent-cyan">
            <h4>🌅 毎朝：放送制作ライン</h4>
            ライブ気象・地震情報の取得から、台本執筆・校閲・音声合成・数式BGM合成・ポータル公開までを一気に実行し、毎朝7時の番組を届けます。
          </div>
          <div class="tech-mini-card is-accent-amber">
            <h4>🌙 毎晩19時：巡回取材ライン</h4>
            小平市内の $SPOT_COUNT スポットを2階層で巡回取材。公式の一次発表だけを裏取りし、「小平スポット取材手帳」と翌朝の話題ストックを育てます。
          </div>
          <div class="tech-mini-card is-accent-violet">
            <h4>🗓️ 毎週：編成＆季節アート</h4>
            編集長AIプランナーが2週間先を調査して週間テーマを設計。実写写真に基づく週次季節バナーも3案制作＆5軸目視採点で仕上げます。
          </div>
        </div>
        <figure class="diagram-figure">
          <div class="diagram-swipe-hint">↔ 図解は左右にスワイプして拡大・確認できます</div>
          <div class="diagram-scroll">
            $SVG_DIAGRAM_1
          </div>
          <figcaption class="diagram-caption">図解①：3つの自動運行サイクルが共通の記憶＆取材データベースとGitHub Pagesポータルを循環させる最新全体図</figcaption>
        </figure>
      </div>
    </section>

    <!-- Chapter 2 -->
    <section class="card tech-chapter" id="sec-2">
      <div class="section-head">
        <h2>2. ステップ1 ― ライブ情報・小平優先地震フィルタ・$SPOT_COUNTスポット台帳</h2>
        <span class="hint">ライブ情報収集係・番組編成エンジン</span>
      </div>
      <div class="tech-body">
        <p>
          ラジオらしさの命は「まさに今朝の天気や地震」と「毎日かぶらない小平の多彩な話題」です。台本を書き始める前に、ライブ情報収集係と番組編成エンジンが外部のオープンAPIと蓄積された台帳・記憶を一気に合流させます。
        </p>
        <div class="beginner-box">
          <strong>🔰 かみ砕きメモ：「API（エーピーアイ）」ってなに？</strong>
          プログラム同士がデータを受け渡しするための「レストランの注文窓口」です。私たちがブラウザで天気サイトを目で見て調べる代わりに、Pythonのプログラムが外部の注文窓口へリクエストを送ると、小平市の気温・湿度・降水確率が整理された <strong>JSON</strong> 形式で1秒以内に届きます。
        </div>
        <div class="tech-grid-2">
          <div class="tech-mini-card is-accent-cyan">
            <h4>☁ Open-Meteo API（小平ピンポイント天気）</h4>
            小平市中心の緯度・経度（<strong>35.7285, 139.4775</strong>）を指定し、今朝の気温・湿度・風速・3日予報を取得。寒暖差が9℃以上なら「服装調整注意」、湿度45%以下なら「乾燥・火の元注意」といった番組用アドバイスも自動生成します。
          </div>
          <div class="tech-mini-card is-accent-rose">
            <h4><span class="tech-badge-inline is-upd">進化</span>🌋 P2PQuake API v2（小平優先フィルタ）</h4>
            直近48時間の地震履歴を取得し、<strong>①小平市で揺れを観測した地震（震度1以上・震度不問）</strong>と<strong>②他地域の最大震度4以上／津波警報・注意報</strong>だけを抽出。同じ地震の速報・詳細報は1件に統合し、関東震度4以上／全国5弱以上なら <strong>+4分の緊急防災特集</strong> を自動発動して放送尺を守りながら安心を届けます。
          </div>
          <div class="tech-mini-card is-accent-amber">
            <h4>📅 jpholiday ＆ 記念日・事前編成台帳</h4>
            日本の祝日判定ライブラリ <code>jpholiday</code> が土日だけでなく国民の祝日・振替休日も自動判定し、<strong>平日約10分（約3,200字）から15分拡大版（約4,800字）</strong>へ自動切替（上限21分）。記念日＆イベント台帳によるカウントダウン、事前編成カレンダー台帳の固定リクエスト優先、翌日の予告文生成まで連動します。
          </div>
          <div class="tech-mini-card is-accent-forest">
            <h4><span class="tech-badge-inline is-new">新設</span>🧠 3層重複ガード ＆ $SPOT_COUNTスポット台帳</h4>
            日常の地域話題は<strong>直近28日間</strong>、7人の曜日別専門家の解説キーワードは<strong>過去90日間</strong>、さらに <strong>$CATEGORY_COUNTジャンル・$SPOT_COUNTか所の「小平スポット台帳」</strong> は<strong>90日クールダウン</strong>で重複回避。季節適合と市内エリアの偏りを調整しながら、未紹介スポットを均等に提案します。
          </div>
        </div>
        <figure class="diagram-figure">
          <div class="diagram-swipe-hint">↔ 図解は左右にスワイプして拡大・確認できます</div>
          <div class="diagram-scroll">
            $SVG_DIAGRAM_2
          </div>
          <figcaption class="diagram-caption">図解②：ライブAPI・祝日判定・小平$SPOT_COUNTスポット台帳・事前編成・防災ノート記憶が番組編成司令塔へ合流する構造</figcaption>
        </figure>
      </div>
    </section>

    <!-- Chapter 3 -->
    <section class="card tech-chapter" id="sec-3">
      <div class="section-head">
        <h2>3. ステップ2 ― 毎晩19時の一次ソース巡回取材 ＆「小平スポット取材手帳」</h2>
        <span class="hint">新設：巡回取材・検証マネージャー</span>
      </div>
      <div class="tech-body">
        <p>
          放送日の朝に慌てて調べるだけでは、季節ごとの変化や休業・リニューアル情報を見落としやすくなります。そこで新設したのが、<strong>毎晩19:00に動く2階層の定時巡回取材システム</strong>です。$SPOT_COUNTか所すべての「スポット別取材ドシエ」を育て、放送の正確さとリスナー向け読み物の両方を支えています。
        </p>
        <div class="beginner-box">
          <strong>🔰 かみ砕きメモ：なぜ「変化がなかった日」もわざわざ記録するの？</strong>
          街の記者さんがお店の公式ページを見て「今日もいつも通り営業中だったよ」と手帳に日付をメモしておくのと同じです。もし毎回「ニュース記事」として書き足してしまうと、同じ内容ばかり溜まって読みにくくなります。そこで本システムは、<strong>変化がない日は「最終確認日」だけを更新する確認チェックイン方式</strong>を採用し、鮮度と読みやすさを両立しています。
        </div>
        <div class="tech-grid-2">
          <div class="tech-mini-card is-accent-amber">
            <h4>🔄 2階層・公平ローテーション巡回</h4>
            営業変更やイベントが多い<strong>高頻度グループ（$HIGH_COUNTか所）</strong>から毎日10件（約4〜5日周期）、公園や史跡・インフラなど安定している<strong>低頻度グループ（$LOW_COUNTか所）</strong>から毎日5件（約16日周期）を自動で順番に選定します。
          </div>
          <div class="tech-mini-card is-accent-cyan">
            <h4>🛡️ 二段階一次ソース検証 ＆ 低信頼サイト遮断</h4>
            「Pass 1 巡回調査 → Pass 2 一次発表だけで裏取り」を徹底。自治体や施設公式・公式SNSのみを採用し、<strong>低信頼のまとめブログは自動ブロックリストで遮断</strong>。確認できない噂は放送禁止の隔離欄へ分離します。
          </div>
          <div class="tech-mini-card is-accent-forest">
            <h4>✅ 確認チェックインで重複ゼロ</h4>
            前回取材から状況が変わっていないスポットは、記事を水増しせず確認チェックインとして最終確認日・URL・ひとことメモだけを更新。常に「いつ一次確認したか」がわかる信頼性の高い台帳を維持します。
          </div>
          <div class="tech-mini-card is-accent-rose">
            <h4>📖 読み物「取材手帳」＆ 長期特集育成</h4>
            取材ドシエには読み物エッセイ、徒歩圏や歴史で結ぶ<strong>双方向スポット接続</strong>、次回の追跡ネタ、過去放送回リンクを蓄積。複数回の取材で変化が積み重なったスポットは<strong>長期特集の種</strong>として自動検出されます。
          </div>
        </div>
        <figure class="diagram-figure">
          <div class="diagram-swipe-hint">↔ 図解は左右にスワイプして拡大・確認できます</div>
          <div class="diagram-scroll">
            $SVG_DIAGRAM_3
          </div>
          <figcaption class="diagram-caption">図解③：2階層ローテーション選定から一次ソース二段階検証、変化あり／変化なし分岐を経て取材手帳＆朝ラジオへ還流するフロー</figcaption>
        </figure>
      </div>
    </section>

    <!-- Chapter 4 -->
    <section class="card tech-chapter" id="sec-4">
      <div class="section-head">
        <h2>4. ステップ3 ― 台本制作＆二段階校閲（ローカルAI運用 × 3段階ハイブリッドAPI）</h2>
        <span class="hint">台本制作・校閲エンジン</span>
      </div>
      <div class="tech-body">
        <p>
          現在の番組台本づくりは、<strong>通常運行の「Antigravity ローカル制作ライン」</strong>と、手動・バックアップ用の<strong>「クラウド3段階ハイブリッドAPIパイプライン」</strong>の二刀流です。どちらの経路で作っても、最後にまったく同じ<strong>厳格品質バリデーションゲート</strong>を通過しないと放送台本として確定されません。
        </p>
        <div class="beginner-box">
          <strong>🔰 かみ砕きメモ：なぜAIが嘘をつくことがあるの？どう防いでるの？</strong>
          大規模言語モデル（LLM）は学習した記憶だけで自然な文章を書くのが得意ですが、今年のイベント日程や振替休館日などを思い込みで混ぜてしまう<strong>ハルシネーション（もっともらしい誤情報）</strong>が起きることがあります。そこで「まず一次ソースを検索して調べる」「書いた後にもう一度独立して裏取りする」の二重チェックで、誤情報をシャットアウトしています。
        </div>
        <figure class="diagram-figure">
          <div class="diagram-swipe-hint">↔ 図解は左右にスワイプして拡大・確認できます</div>
          <div class="diagram-scroll">
            $SVG_DIAGRAM_4
          </div>
          <figcaption class="diagram-caption">図解④：通常運行（Antigravity）と予備経路（Hydrogen → Neon → Hydrogen）が共通の品質ゲートで検証される構造</figcaption>
        </figure>

        <h3>台本は「画面で読む用」と「声で読む用」を分けて保存（JSON構造化出力）</h3>
        <p>
          台本は単なる文章ではなく、プログラムが正確に読み込める設計図形式（<strong>JSON</strong>）で生成されます。1セリフの中に<strong>画面表示用の <code>text</code></strong> と<strong>音声合成用の <code>tts_text</code></strong> を分けているのがポイントです。最近は<strong>「通常の漢字はそのまま残し、誤読しやすい地名・施設名・英略語だけをピンポイントでかな・カタカナに開く」</strong>ルールに洗練され、自然な抑揚と正確な発音を両立しています。
        </p>
        <div class="code-sample"><span class="code-comment">// 日別放送台本データに保存される1セリフ分の構造イメージ</span>
{
  "speaker": "koharu",
  "text": "小平市の平櫛田中彫刻美術館から、防災マップ片手にお散歩してみたいです！", <span class="code-comment">// 画面表示用（タグなし）</span>
  "tts_text": "こだいら市のひらくし・でんちゅう・ちょうこくびじゅつかんから、&lt;short pause&gt; 防災マップ片手にお散歩してみたいです！&lt;laugh&gt;", <span class="code-comment">// 読み上げ用（難読のみかな＋感情タグ）</span>
  "style": "bright, cheerful, curious Japanese morning radio host", <span class="code-comment">// 英語の演技ディレクション</span>
  "pause_after": 0.34 <span class="code-comment">// 次の人が話すまでの「間」（秒）</span>
}</div>
        <div class="tech-grid-2">
          <div class="tech-mini-card is-accent-cyan">
            <h4>🛡️ 品質ゲート「漢字比率10%以上」＆ 各種検査</h4>
            読み間違いを防ごうと全文をひらがなにしすぎると、音声AIのイントネーションが不自然になります。そこで<strong>漢字比率10%以上</strong>、感情タグ20個以上、ト書きゼロ、全リンクHTTPS確認、90日スポット重複警告をプログラムで自動検査しています。
          </div>
          <div class="tech-mini-card is-accent-amber">
            <h4>😊 小春キャラクター保護の校閲ルール</h4>
            校閲担当は開館日や防災数値（耐震基準年や胸骨圧迫の回数など）を厳しく監査しますが、<strong>「小春が初心者としてお茶目に予想して、すぐ次のターンで平蔵や専門家が優しく訂正している箇所」</strong>は番組の魅力として残す特別ルールを採用しています。
          </div>
        </div>
        <div class="tech-spec-box">
          <strong>クラウド3段階ハイブリッドAPI（バックアップ経路）の役割分担：</strong>
          Phase A 調査（<code>Gemini 4 Hydrogen</code> + <strong>Google Search Grounding</strong>）→ Phase B 台本執筆（<code>Gemini 4 Neon</code> の JSON 構造化出力）→ Phase C 自動校閲（<code>Gemini 4 Hydrogen</code> + Google検索で問題箇所だけピンポイント修正パッチ適用）。さらに毎週の<strong>編集長AIプランナー</strong>が2週間先を調査し、週間テーマ軸を組み立てます。
        </div>
      </div>
    </section>

    <!-- Chapter 5 -->
    <section class="card tech-chapter" id="sec-5">
      <div class="section-head">
        <h2>5. ステップ4 ― 声の演技（Gemini 3.8 Flash TTS）＆ NumPy数式BGM・音響DSP</h2>
        <span class="hint">音声合成＆音響マスタリング卓</span>
      </div>
      <div class="tech-body">
        <p>
          品質ゲートを通った台本を受け取るのが、音声合成＆音響マスタリング卓と数式BGMシンセサイザーです。声の演技を引き出すだけでなく、本物のFMラジオ局のミキサー卓と同じデジタル信号処理（DSP）を <strong>Python</strong>・<strong>NumPy</strong>・<strong>FFmpeg</strong> で自動実行しています。
        </p>
        <div class="beginner-box">
          <strong>🔰 かみ砕きメモ：著作権フリー！BGMを「数式」から作ってるって本当？</strong>
          はい！外部の音楽素材をダウンロードせず、<strong>NumPy という数値計算ライブラリを使って高校数学のサイン波（sin）を何重にも足し合わせ、楽器の音色をゼロから合成</strong>しています。ローズ風の温かなエレキピアノも、朝のチャイムも、ベル音も、すべて44,100 Hzの音の波として計算し、マルチタップ・ステレオリバーブで自然な残響を付けています。
        </div>
        <figure class="diagram-figure">
          <div class="diagram-swipe-hint">↔ 図解は左右にスワイプして拡大・確認できます</div>
          <div class="diagram-scroll">
            $SVG_DIAGRAM_5
          </div>
          <figcaption class="diagram-caption">図解⑤：flexティア対応TTS・数式BGM・ジングルを0.16秒先読みダッキングで合成し、-16 LUFSへ仕上げる音響回路</figcaption>
        </figure>

        <div class="tech-grid-2">
          <div class="tech-mini-card is-accent-rose">
            <h4><span class="tech-badge-inline is-upd">強化</span>🎙 flex ティア優先・分割復旧・SHA-256キャッシュ</h4>
            <code>Gemini 3.8 Flash TTS</code> のマルチスピーカーAPIへ「最大2話者・4ターン・420文字以内（長文200文字超はソロ分離）」で送信。まず低コストな <strong>flex ティア</strong> で合成し、混雑や非対応時は自動で <strong>standard ティア</strong> へ切り替えます。さらにハードウォッチドッグで応答固まりを防ぎ、失敗時は<strong>適応的ブロック分割＆再結合（Adaptive Split）</strong>で復旧。日次上限時は無駄打ちせず即停止し、全ブロックを <strong>SHA-256</strong> ハッシュで音声キャッシュ保管庫に保存します。
          </div>
          <div class="tech-mini-card is-accent-forest">
            <h4>🎚 先読みダッキング・-16 LUFS・9人自己紹介ボイス</h4>
            BGMが声を邪魔しないよう、話し始める <strong>0.16秒前から先読みして</strong> 音量を <code>0.36</code> から <code>0.11</code> へ滑らかに減衰（BGM自体も <code>4,200 Hz</code> ローパス処理）。各発話はRMS <code>-20 dBFS</code> に揃え、最後は <strong>FFmpeg</strong> で <code>70 Hz</code> ハイパスと <strong>-16 LUFS</strong> 正規化を行い <code>112 kbps</code> ステレオMP3と秒数タイムライン台帳を出力。同じ音響卓で<strong>出演者 $CAST_INTRO_COUNT 人全員の自己紹介ボイス</strong>も制作しています。
          </div>
        </div>

        $TTS_DEMO_LAB_HTML

        <h3>出演者・AIゲストの専用ボイス＆ステレオ定位割り当て</h3>
        <div class="tech-table-wrap">
          <table class="tech-table">
            <thead>
              <tr>
                <th>出演者 / 担当</th>
                <th>役割・テーマ</th>
                <th>Gemini 3.8 Flash TTS ボイス名</th>
                <th>ステレオ定位 / 特徴</th>
              </tr>
            </thead>
            <tbody>
              $VOICE_ROWS_HTML
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- Chapter 6 -->
    <section class="card tech-chapter" id="sec-6">
      <div class="section-head">
        <h2>6. ステップ5 ― 実写アンカーAIイラスト ＆ 独自防災タウンマップ地図生成</h2>
        <span class="hint">新設：季節バナー・水彩画・防災地図レンダラー</span>
      </div>
      <div class="tech-body">
        <p>
          聴くだけでなく「見て楽しめる」地域メディアにするため、新しく加わったのが<strong>写真アンカー方式のAIイラスト制作</strong>と、<strong>独自タイルを使った2段階ロケーター地図の自動レンダリング</strong>です。
        </p>
        <div class="beginner-box">
          <strong>🔰 かみ砕きメモ：AIイラストなのに、なぜ小平の建物や高さが本物そっくりなの？</strong>
          AIに名前だけで描かせると「なんとなくそれっぽい別の建物」になりがちです。そこで本番組では、<strong>Wikimedia Commons</strong> や公式ページの<strong>実写写真（全景1枚＋細部1枚）</strong>と不変の<strong>「9人基準キャスト参照シート」</strong>の<strong>厳密3枚だけを見本に渡す</strong>「実写アンカー方式」を採用。さらに完成した画像を実写と並べて5項目で目視採点し、合格したものだけを公開しています。
        </div>
        <figure class="diagram-figure">
          <div class="diagram-swipe-hint">↔ 図解は左右にスワイプして拡大・確認できます</div>
          <div class="diagram-scroll">
            $SVG_DIAGRAM_6
          </div>
          <figcaption class="diagram-caption">図解⑥：左＝実写3枚参照のAIイラスト＆5軸目視QC、右＝512px Retina XYZタイルから広域・詳細の2段階地図を生成</figcaption>
        </figure>

        <div class="tech-grid-3">
          <div class="tech-mini-card is-accent-violet">
            <h4><span class="tech-badge-inline is-new">新設</span>🖼️ 週次季節バナー（5ルール・3案）</h4>
            12か月の季節プロファイルで服装・植生・開館状況を調整し、実写3枚参照でA/B/Cの3案を制作。<strong>建築再現度・実寸スケール・人物同一性・季節/開館整合・文字崩れゼロ</strong>の5軸で目視採点し、週次季節バナー台帳へ永久保存（現在 <strong>$BANNER_COUNT 週分</strong>。過去回を再生すると当時の季節バナーが蘇ります）。
          </div>
          <div class="tech-mini-card is-accent-rose">
            <h4><span class="tech-badge-inline is-new">新設</span>🎨 水彩スポット画 ＆ 9人肖像</h4>
            取材手帳のイラストは<strong>手描き水彩＋セピア細ペン線画</strong>で統一し、現在 <strong>$ART_COUNT 枚</strong>を公開中。看板の文字崩れを防ぐ<strong>文字化けゼロルール</strong>を徹底し、混雑や利用枠制限（503/429）を避けるため<strong>完全直列・18秒インターバル制御</strong>で丁寧に生成しています。
          </div>
          <div class="tech-mini-card is-accent-forest">
            <h4><span class="tech-badge-inline is-new">新設</span>🗺️ 防災タウンマップ独自地図</h4>
            OpenStreetMap＋小平市防災タウンマップ基盤の <strong>512px Retina XYZタイル</strong> を、<code>WGS84</code> から <code>Webメルカトル</code> 座標変換で正確にステッチング。2倍スーパーサンプリング描画の精度リング付きピン・方位記号・縮尺バーを重ね、<strong>広域（zoom 14・500m）</strong>と<strong>詳細（zoom 17・100m）</strong>の2段階PNG地図を全 <strong>$MAP_COUNT スポット</strong>で自動生成しています。
          </div>
        </div>
      </div>
    </section>

    <!-- Chapter 7 -->
    <section class="card tech-chapter" id="sec-7">
      <div class="section-head">
        <h2>7. ステップ6 ― サーバー不要の多機能ポータル ＆ ハイブリッド自動配信運用</h2>
        <span class="hint">静的ポータル生成エンジン・GitHub Pages</span>
      </div>
      <div class="tech-body">
        <p>
          番組サイトは、データベースや常駐サーバーを持たない<strong>静的ポータル</strong>です。静的ポータル生成エンジンが <strong>HTML・CSS・JavaScript・MP3・PNG/JPEG</strong> 一式を一括ビルドし、<strong>GitHub Pages</strong> から世界中に軽快配信しています。
        </p>
        <div class="beginner-box">
          <strong>🔰 かみ砕きメモ：なぜ「HTMLの中にJSONを埋め込む」仕組みなの？</strong>
          通常のブラウザにはセキュリティ制限（<strong>CORS</strong>）があるため、ネットサーバーを通さずにパソコン上のHTMLファイルを直接開くと、外部のデータファイルを読み込めません。そこで本ポータルでは、台本・秒数タイムライン・カレンダー・スポット情報をHTML内のデータ領域へ直接埋め込んでいます。おかげで、GitHub Pages上でもオフラインのPC直開きでも、まったく同じように同期再生・検索ができます。
        </div>
        <figure class="diagram-figure">
          <div class="diagram-swipe-hint">↔ 図解は左右にスワイプして拡大・確認できます</div>
          <div class="diagram-scroll">
            $SVG_DIAGRAM_7
          </div>
          <figcaption class="diagram-caption">図解⑦：Antigravity ローカル定時運行から GitHub Pages 即時公開、多機能リスナーポータルへ届く全体フロー</figcaption>
        </figure>

        <h3>大きく拡充されたリスナー向けポータルページ</h3>
        <div class="tech-grid-2">
          <div class="tech-mini-card is-accent-forest">
            <h4>🎧 最新回プレーヤー ＆ シンプル聴取ページ</h4>
            最新回ページは内側スクロールを廃止してスマホでも快適に全編台本を読め、<code>audio.timeupdate</code> で再生秒数と台本が双方向同期。さらに「とにかく聴くだけ」に特化した<strong>シンプル聴取ページ</strong>は、日替わりドロップダウンで過去回もワンタップ再生できます。
          </div>
          <div class="tech-mini-card is-accent-amber">
            <h4>📒 小平スポット取材手帳 ＆ 手書き風・防災ノート</h4>
            <strong>取材手帳</strong>（$DOSSIER_COUNT 単独記事）はジャンル・検索・関連リンク・水彩画・2段階防災地図まで統合。<strong>防災ノート</strong>は手書き罫線と文字行をピクセル単位で同期させ、天気アイコン付きの成長日記として読めます。
          </div>
          <div class="tech-mini-card is-accent-cyan">
            <h4><span class="tech-badge-inline is-new">新設</span>📲 各回OGP付きSNSシェア専用ページ</h4>
            放送回ごとの週次季節バナー・見出し・概要を <strong>OGP</strong> メタ情報として備えたシェア専用ページを自動生成。スマホでは <strong>Web Share API</strong> のOS標準共有シートを優先起動し、LINE・X・URLコピーからも目的の回を直接再生できます。
          </div>
          <div class="tech-mini-card is-accent-violet">
            <h4>🔐 ハイブリッド配信運用 ＆ APIキー保護</h4>
            現在は <strong>Antigravity のローカル定時運行</strong>（毎朝放送・毎晩19:00巡回・毎週編成＆バナー）を主軸とし、更新を <strong>GitHub</strong> へプッシュすると <strong>GitHub Pages 自動公開ワークフロー</strong> が即デプロイします。クラウド側の定期実行cronは停止し、手動・バックアップ専用ワークフローとして待機。APIキーはローカル秘密設定ファイルと暗号化された <strong>GitHub Secrets</strong> で厳重管理し、公開側には一切残しません。
          </div>
        </div>

        <div class="tech-cta-row">
          <a class="btn-link" href="index.html">最新回のラジオを聴く →</a>
          <a class="btn-link" style="background:#0891b2;" href="listen.html">シンプル聴取ページ →</a>
          <a class="btn-link" style="background:#166534;" href="spots/index.html">小平スポット取材手帳 →</a>
          <a class="btn-link" style="background:#b45309;" href="calendar.html">放送内容カレンダー →</a>
          <a class="btn-link" style="background:#4338ca;" href="cast.html">出演者プロフィール＆ボイス →</a>
          <a class="btn-link" style="background:#9d174d;" href="characters.html">防災ノート →</a>
        </div>
      </div>
    </section>
  </main>

  <footer>毎朝7時！こだいら防災＆まちラジオ（東京都小平市）／ AIオーケストレーション技術ガイド（最新版）</footer>

  <script type="application/json" id="tech-talk-data">$PAYLOAD_JSON</script>
  <script>
    (function () {
      const data = JSON.parse(document.getElementById("tech-talk-data").textContent);
      const audio = document.getElementById("tech-audio");
      const btnPlay = document.getElementById("tech-btn-play");
      const btnBack = document.getElementById("tech-btn-back");
      const btnFwd = document.getElementById("tech-btn-fwd");
      const btnAutoScroll = document.getElementById("tech-btn-autoscroll");
      const btnSpeedCycle = document.getElementById("tech-btn-speed-cycle");
      const scrubber = document.getElementById("tech-scrubber");
      const timeReadout = document.getElementById("tech-time-readout");
      const nowChapter = document.getElementById("tech-now-chapter");
      const chapterList = document.getElementById("tech-chapter-list");
      const transcriptBody = document.getElementById("tech-transcript-body");
      const speedButtons = Array.from(document.querySelectorAll("#tech-speed-group button"));

      const speedRates = [1.0, 1.15, 1.25, 1.5, 0.9];
      let speedIdx = 0;
      let autoScroll = true;
      let isScrubbing = false;
      let lastActiveLineIdx = -1;
      let lastActiveSegId = null;

      function fmtTime(sec) {
        const s = Math.max(0, Math.floor(sec || 0));
        return String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0");
      }

      if (data.has_audio) {
        audio.src = data.audio_src;
      } else {
        document.getElementById("tech-audio-pending").style.display = "block";
        btnPlay.disabled = true;
        btnBack.disabled = true;
        btnFwd.disabled = true;
        scrubber.disabled = true;
        nowChapter.textContent = "音声は収録準備中です（下の読み上げ原稿をご覧いただけます）";
      }

      const totalEst = data.total_duration_sec || 1700;
      scrubber.max = String(totalEst);
      timeReadout.textContent = "00:00 / " + fmtTime(totalEst);

      const chapterButtons = new Map();
      const flatLines = [];

      (data.segments || []).forEach((seg, segIdx) => {
        const cBtn = document.createElement("button");
        cBtn.type = "button";
        cBtn.className = "chapter-btn";
        const tcSpanTop = document.createElement("span");
        tcSpanTop.className = "chapter-tc";
        tcSpanTop.textContent = fmtTime(seg.start_sec) + " 〜 " + fmtTime(seg.end_sec);
        const titleSpanTop = document.createElement("span");
        titleSpanTop.className = "chapter-title";
        titleSpanTop.textContent = (segIdx + 1) + ". " + seg.title;
        cBtn.appendChild(tcSpanTop);
        cBtn.appendChild(titleSpanTop);
        cBtn.addEventListener("click", () => {
          const targetDiv = document.getElementById("seg-div-" + segIdx);
          if (!data.has_audio) {
            if (targetDiv) targetDiv.scrollIntoView({ behavior: "smooth", block: "start" });
            return;
          }
          audio.currentTime = seg.start_sec;
          audio.play().catch(() => {});
        });
        chapterList.appendChild(cBtn);
        chapterButtons.set(seg.id, cBtn);

        const divEl = document.createElement("div");
        divEl.className = "seg-divider";
        divEl.id = "seg-div-" + segIdx;
        const sTitle = document.createElement("span");
        sTitle.textContent = (segIdx + 1) + ". " + seg.title;
        const sTc = document.createElement("span");
        sTc.className = "chapter-tc";
        sTc.textContent = fmtTime(seg.start_sec);
        divEl.appendChild(sTitle);
        divEl.appendChild(sTc);
        transcriptBody.appendChild(divEl);

        (seg.lines || []).forEach((line) => {
          const row = document.createElement("div");
          row.className = "line-item";
          const tc = document.createElement("span");
          tc.className = "line-tc";
          tc.textContent = fmtTime(line.start_sec);

          const sp = document.createElement("span");
          sp.className = "speaker-pill " + (line.speaker === "guest" ? "speaker-neon" : ("speaker-" + line.speaker));
          sp.textContent = line.speaker_name;

          const txt = document.createElement("span");
          txt.className = "line-text";
          txt.textContent = line.text;

          row.appendChild(tc);
          row.appendChild(sp);
          row.appendChild(txt);
          row.addEventListener("click", () => {
            if (!data.has_audio) return;
            audio.currentTime = line.start_sec;
            audio.play().catch(() => {});
          });
          transcriptBody.appendChild(row);
          flatLines.push({ ...line, segId: seg.id, segTitle: seg.title, el: row });
        });
      });

      function applySpeed(rate) {
        audio.playbackRate = rate;
        btnSpeedCycle.textContent = rate + "x";
        speedButtons.forEach((b) => {
          b.classList.toggle("is-selected", parseFloat(b.dataset.rate || "1") === rate);
        });
      }

      function updateSyncUI() {
        const cur = audio.currentTime || 0;
        const total = Number.isFinite(audio.duration) ? audio.duration : totalEst;
        if (!isScrubbing) {
          scrubber.max = String(total || totalEst);
          scrubber.value = String(cur);
        }
        timeReadout.textContent = fmtTime(cur) + " / " + fmtTime(total);

        if (!data.segments || data.segments.length === 0) return;
        let activeSeg = data.segments[0];
        for (const seg of data.segments) {
          if (cur >= seg.start_sec) activeSeg = seg;
        }
        if (activeSeg && activeSeg.id !== lastActiveSegId) {
          if (lastActiveSegId && chapterButtons.has(lastActiveSegId)) {
            chapterButtons.get(lastActiveSegId).classList.remove("active");
          }
          if (chapterButtons.has(activeSeg.id)) {
            chapterButtons.get(activeSeg.id).classList.add("active");
          }
          nowChapter.textContent = activeSeg.title;
          lastActiveSegId = activeSeg.id;
        }

        let activeLineIdx = -1;
        for (let i = 0; i < flatLines.length; i++) {
          const l = flatLines[i];
          if (cur >= l.start_sec && cur <= l.end_sec + 0.35) {
            activeLineIdx = i;
            break;
          }
          if (cur >= l.start_sec) activeLineIdx = i;
        }
        if (activeLineIdx !== lastActiveLineIdx) {
          if (lastActiveLineIdx >= 0 && flatLines[lastActiveLineIdx]) {
            flatLines[lastActiveLineIdx].el.classList.remove("active");
          }
          if (activeLineIdx >= 0 && flatLines[activeLineIdx]) {
            const activeEl = flatLines[activeLineIdx].el;
            activeEl.classList.add("active");
            if (autoScroll && !audio.paused) {
              activeEl.scrollIntoView({ block: "nearest", behavior: "smooth" });
            }
          }
          lastActiveLineIdx = activeLineIdx;
        }
      }

      btnPlay.addEventListener("click", () => {
        if (!data.has_audio) return;
        if (audio.paused) audio.play().catch(() => {});
        else audio.pause();
      });
      btnBack.addEventListener("click", () => {
        if (!data.has_audio) return;
        audio.currentTime = Math.max(0, audio.currentTime - 15);
        updateSyncUI();
      });
      btnFwd.addEventListener("click", () => {
        if (!data.has_audio) return;
        const total = Number.isFinite(audio.duration) ? audio.duration : totalEst;
        audio.currentTime = Math.min(total, audio.currentTime + 15);
        updateSyncUI();
      });
      btnAutoScroll.addEventListener("click", () => {
        autoScroll = !autoScroll;
        btnAutoScroll.textContent = autoScroll ? "追従ON" : "追従OFF";
        btnAutoScroll.classList.toggle("active-toggle", autoScroll);
      });
      speedButtons.forEach((btn) => {
        btn.addEventListener("click", () => {
          const rate = parseFloat(btn.dataset.rate || "1");
          const found = speedRates.indexOf(rate);
          if (found >= 0) speedIdx = found;
          applySpeed(rate);
        });
      });
      btnSpeedCycle.addEventListener("click", () => {
        speedIdx = (speedIdx + 1) % speedRates.length;
        applySpeed(speedRates[speedIdx]);
      });
      scrubber.addEventListener("input", () => {
        isScrubbing = true;
        const total = Number.isFinite(audio.duration) ? audio.duration : totalEst;
        timeReadout.textContent = fmtTime(Number(scrubber.value)) + " / " + fmtTime(total);
      });
      scrubber.addEventListener("change", () => {
        audio.currentTime = Number(scrubber.value);
        isScrubbing = false;
        updateSyncUI();
      });
      audio.addEventListener("play", () => {
        btnPlay.textContent = "❚❚ 一時停止";
        stopDemoPlayback(false);
      });
      audio.addEventListener("pause", () => { btnPlay.textContent = "▶ 対談を再生"; });
      audio.addEventListener("ended", () => { btnPlay.textContent = "▶ もう一度再生"; });
      audio.addEventListener("timeupdate", updateSyncUI);
      audio.addEventListener("loadedmetadata", updateSyncUI);

      // Interactive TTS Comparison Lab controller (independent dry-voice audio)
      const demoAudio = document.getElementById("tech-demo-audio");
      const demoStatusBar = document.getElementById("demo-status-bar");
      const demoPlayBtns = Array.from(document.querySelectorAll("[data-demo-play]"));
      const demoPairBtns = Array.from(document.querySelectorAll("[data-demo-pair]"));
      const btnJumpDemoTalk = document.getElementById("btn-jump-demo-talk");
      const demoMap = data.demos || {};
      const demoPairs = {
        reading: ["reading_raw", "reading_opt"],
        emotion: ["emotion_flat", "emotion_rich"],
      };
      const defaultStatusText = "聴きたいボタンをタップすると、BGMなしの素の声で再生されます。";
      let activeDemoId = null;
      let activePairKey = null;
      let pairStep = 0;
      let pairTimer = null;

      function clearDemoUI() {
        document.querySelectorAll(".demo-clip-card.is-playing").forEach((el) => {
          el.classList.remove("is-playing");
        });
        demoPlayBtns.forEach((btn) => {
          const defaultLbl = btn.dataset.defaultLabel || "▶ 聴く";
          btn.textContent = defaultLbl;
        });
        demoPairBtns.forEach((btn) => {
          btn.classList.remove("is-playing");
          btn.textContent = btn.dataset.defaultLabel || "▶ A → B 連続で聴き比べる";
        });
      }

      function setDemoStatus(msg, isActive) {
        if (!demoStatusBar) return;
        demoStatusBar.textContent = msg;
        demoStatusBar.classList.toggle("is-active", !!isActive);
      }

      function stopDemoPlayback(resetStatus) {
        if (pairTimer !== null) {
          window.clearTimeout(pairTimer);
          pairTimer = null;
        }
        if (demoAudio && !demoAudio.paused) {
          demoAudio.pause();
        }
        activeDemoId = null;
        activePairKey = null;
        pairStep = 0;
        clearDemoUI();
        if (resetStatus) {
          setDemoStatus(defaultStatusText, false);
        }
      }

      function startSingleDemo(demoId, fromPair) {
        const meta = demoMap[demoId];
        if (!demoAudio || !meta || !meta.has_audio) return;
        if (!audio.paused) audio.pause();
        clearDemoUI();
        activeDemoId = demoId;
        const card = document.querySelector('[data-demo-card="' + demoId + '"]');
        const playBtn = document.querySelector('[data-demo-play="' + demoId + '"]');
        if (card) card.classList.add("is-playing");
        if (playBtn) playBtn.textContent = "❚❚ 停止";
        if (fromPair && activePairKey) {
          const pBtn = document.querySelector('[data-demo-pair="' + activePairKey + '"]');
          if (pBtn) {
            pBtn.classList.add("is-playing");
            pBtn.textContent = "❚❚ 連続再生を停止";
          }
          setDemoStatus("♪ 連続聴き比べ中 (" + (pairStep + 1) + "/2)：" + meta.label, true);
        } else {
          setDemoStatus("♪ 再生中：" + meta.label, true);
        }
        demoAudio.src = meta.src;
        demoAudio.currentTime = 0;
        demoAudio.play().catch(() => {
          stopDemoPlayback(false);
          setDemoStatus("再生できませんでした。もう一度タップしてください。", false);
        });
      }

      demoPlayBtns.forEach((btn) => {
        const id = btn.dataset.demoPlay;
        const meta = demoMap[id];
        if (!meta || !meta.has_audio) {
          btn.disabled = true;
          return;
        }
        btn.addEventListener("click", () => {
          if (activeDemoId === id && activePairKey === null && demoAudio && !demoAudio.paused) {
            stopDemoPlayback(true);
            return;
          }
          stopDemoPlayback(false);
          startSingleDemo(id, false);
        });
      });

      demoPairBtns.forEach((btn) => {
        const pairKey = btn.dataset.demoPair;
        const seq = demoPairs[pairKey] || [];
        const allReady = seq.length === 2 && seq.every((id) => demoMap[id] && demoMap[id].has_audio);
        if (!allReady) {
          btn.disabled = true;
          return;
        }
        btn.addEventListener("click", () => {
          if (activePairKey === pairKey) {
            stopDemoPlayback(true);
            return;
          }
          stopDemoPlayback(false);
          activePairKey = pairKey;
          pairStep = 0;
          startSingleDemo(seq[0], true);
        });
      });

      if (demoAudio) {
        demoAudio.addEventListener("ended", () => {
          if (activePairKey) {
            const seq = demoPairs[activePairKey] || [];
            if (pairStep === 0 && seq[1]) {
              pairStep = 1;
              clearDemoUI();
              const pBtn = document.querySelector('[data-demo-pair="' + activePairKey + '"]');
              if (pBtn) {
                pBtn.classList.add("is-playing");
                pBtn.textContent = "❚❚ 連続再生を停止";
              }
              setDemoStatus("… まもなく B（最適化版）を再生します …", true);
              pairTimer = window.setTimeout(() => {
                pairTimer = null;
                if (activePairKey) startSingleDemo(seq[1], true);
              }, 700);
              return;
            }
            const finishedPair = activePairKey;
            stopDemoPlayback(false);
            setDemoStatus(
              "✓ " + (finishedPair === "reading" ? "実験①" : "実験②") + " の A → B 聴き比べが完了しました。気になる側をもう一度再生できます。",
              false
            );
            return;
          }
          stopDemoPlayback(false);
          setDemoStatus("✓ 再生が完了しました。別のボタンで聴き比べてみてください。", false);
        });
      }

      if (btnJumpDemoTalk) {
        btnJumpDemoTalk.addEventListener("click", () => {
          stopDemoPlayback(false);
          const talkSection = document.getElementById("audio-talk");
          if (talkSection) talkSection.scrollIntoView({ behavior: "smooth", block: "start" });
          if (data.has_audio && typeof data.demo_segment_start_sec === "number") {
            audio.currentTime = data.demo_segment_start_sec;
            audio.play().catch(() => {});
          }
        });
      }
    })();
  </script>
</body>
</html>
""")


def _build_voice_rows_html(
    characters: dict[str, Any],
    themes: dict[str, Any],
    neon_voice: str,
) -> str:
    rows: list[str] = []
    koharu = characters["hosts"]["koharu"]
    heizo = characters["hosts"]["heizo"]

    rows.append(
        f"<tr><td><strong>{html.escape(koharu['name'])}</strong></td>"
        f"<td>メインパーソナリティ</td>"
        f"<td><code>{html.escape(koharu['tts']['gemini_voice'])}</code></td>"
        f"<td>pan {koharu['tts']['pan']:+.2f}（やや左）／明るく活発</td></tr>"
    )
    rows.append(
        f"<tr><td><strong>{html.escape(heizo['name'])}</strong></td>"
        f"<td>パートナーキャスター</td>"
        f"<td><code>{html.escape(heizo['tts']['gemini_voice'])}</code></td>"
        f"<td>pan {heizo['tts']['pan']:+.2f}（やや右）／優しく丁寧</td></tr>"
    )
    rows.append(
        f"<tr><td><strong>ネオン</strong>（特別回）</td>"
        f"<td>AIオーケストレーター</td>"
        f"<td><code>{html.escape(neon_voice)}</code></td>"
        f"<td>pan +0.00（中央）／知的で親しみやすい</td></tr>"
    )
    for day_cfg in themes.get("days", {}).values():
        g = day_cfg["guest"]
        rows.append(
            f"<tr><td><strong>{html.escape(g['name'])}</strong>（{html.escape(day_cfg['weekday_ja'])}）</td>"
            f"<td>{html.escape(day_cfg['theme_name'])}</td>"
            f"<td><code>{html.escape(g['voice_name'])}</code></td>"
            f"<td>pan +0.00（中央）／曜日別専門家ゲスト</td></tr>"
        )
    return "\n              ".join(rows)


def _normalize_live_stats(raw: dict[str, Any] | None) -> dict[str, int]:
    defaults = {
        "episode_count": 36,
        "spot_count": 127,
        "category_count": 21,
        "high_patrol_count": 45,
        "low_patrol_count": 82,
        "dossier_count": 127,
        "patrol_entry_count": 246,
        "illustration_count": 153,
        "mapped_spot_count": 127,
        "weekly_banner_count": 4,
        "cast_intro_count": 9,
        "knowledge_count": 35,
    }
    if not isinstance(raw, dict):
        return defaults
    out: dict[str, int] = {}
    for k, dv in defaults.items():
        val = raw.get(k)
        out[k] = int(val) if isinstance(val, int) and val >= 0 else dv
    return out


def _strip_demo_prefix(text: str) -> str:
    return re.sub(r"^【[^】]+】\s*", "", str(text or "")).strip()


def _highlight_tts_tags(text: str) -> str:
    escaped = html.escape(str(text or ""))
    return re.sub(
        r"&lt;([^&]+)&gt;",
        lambda m: f'<span class="demo-tag-pill">&lt;{m.group(1)}&gt;</span>',
        escaped,
    )


def export_tech_demo_clips(
    tech_episode: dict[str, Any],
    gemini_cache_dir: Path,
    out_dir: Path,
) -> dict[str, dict[str, Any]]:
    """Export the 4 cached dry-voice solo TTS demo clips as standalone normalized MP3s."""
    demo_seg = next(
        (seg for seg in (tech_episode.get("segments") or []) if seg.get("id") == "tts_live_demo"),
        None,
    )
    solo_lines = [
        line for line in ((demo_seg or {}).get("lines") or []) if line.get("tts_solo") is True
    ]
    voices_cfg = (tech_episode.get("meta") or {}).get("voices") or {}
    ffmpeg_exe = None
    results: dict[str, dict[str, Any]] = {}

    for spec, line in zip(DEMO_SLOT_SPECS, solo_lines):
        sp = str(line.get("speaker") or "koharu")
        voice_info = voices_cfg.get(sp) or {}
        gemini_voice = str(voice_info.get("gemini_voice") or "")
        style = str(line.get("style") or voice_info.get("default_style") or "")
        tts_text = str(line.get("tts_text") or line.get("text") or "")
        display_text = _strip_demo_prefix(str(line.get("text") or ""))

        cache_payload = {
            "model": "gemini-3.8-flash-tts",
            "speakers": [{"id": sp, "voice": gemini_voice}],
            "turns": [{"speaker": sp, "style": style, "text": tts_text}],
        }
        key = hashlib.sha256(
            json.dumps(cache_payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest()[:24]
        cached_wav = gemini_cache_dir / f"{key}.wav"
        out_mp3 = out_dir / spec["filename"]

        if cached_wav.exists() and cached_wav.stat().st_size > 1000:
            needs_export = (
                not out_mp3.exists()
                or out_mp3.stat().st_size < 1000
                or cached_wav.stat().st_mtime > out_mp3.stat().st_mtime
            )
            if needs_export:
                if ffmpeg_exe is None:
                    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
                out_dir.mkdir(parents=True, exist_ok=True)
                tmp_mp3 = out_dir / f".{out_mp3.stem}.tmp.mp3"
                try:
                    ff_res = subprocess.run(
                        [
                            ffmpeg_exe,
                            "-y",
                            "-i",
                            str(cached_wav),
                            "-af",
                            "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11,aformat=sample_fmts=s16p",
                            "-c:a",
                            "libmp3lame",
                            "-b:a",
                            "112k",
                            "-ar",
                            "44100",
                            "-ac",
                            "2",
                            "-metadata",
                            f"title={spec['label']}",
                            "-metadata",
                            "artist=小春（Gemini 3.8 Flash TTS 実験）",
                            str(tmp_mp3),
                        ],
                        capture_output=True,
                    )
                    if ff_res.returncode != 0:
                        err_tail = (ff_res.stderr or b"").decode("utf-8", errors="replace")[-1200:]
                        raise RuntimeError(
                            f"Failed exporting demo clip {spec['filename']} (rc={ff_res.returncode}):\n{err_tail}"
                        )
                    tmp_mp3.replace(out_mp3)
                finally:
                    tmp_mp3.unlink(missing_ok=True)

        results[spec["id"]] = {
            "id": spec["id"],
            "label": spec["label"],
            "pair": spec["pair"],
            "side": spec["side"],
            "src": f"audio/tech_demos/{spec['filename']}",
            "has_audio": out_mp3.exists() and out_mp3.stat().st_size > 1000,
            "display_text": display_text,
            "tts_text": tts_text,
            "style": style,
        }
    return results


def _build_demo_lab_html(demos: dict[str, dict[str, Any]]) -> str:
    if not demos:
        return ""

    def _clip_card(
        demo_id: str,
        side_label: str,
        btn_label: str,
        note_text: str,
        recommended: bool = False,
        show_style: bool = False,
    ) -> str:
        item = demos.get(demo_id)
        if not item:
            return ""
        rec_cls = " is-recommended" if recommended else ""
        style_block = ""
        if show_style:
            style_block = (
                f'<div class="demo-meta-label">英語演技ディレクション（style）</div>'
                f'<div class="demo-meta-text is-style">{html.escape(item["style"])}</div>'
            )
        return (
            f'<div class="demo-clip-card{rec_cls}" data-demo-card="{html.escape(demo_id)}">'
            f'  <div class="demo-clip-top">'
            f'    <span class="demo-side-pill">{html.escape(side_label)}</span>'
            f'    <button type="button" class="demo-play-btn" data-demo-play="{html.escape(demo_id)}" data-default-label="{html.escape(btn_label)}">{html.escape(btn_label)}</button>'
            f'  </div>'
            f'  <div class="demo-meta-label">TTSへ渡した文字</div>'
            f'  <div class="demo-meta-text">{_highlight_tts_tags(item["tts_text"])}</div>'
            f'  {style_block}'
            f'  <p class="demo-point-note">{html.escape(note_text)}</p>'
            f'</div>'
        )

    reading_quote = html.escape((demos.get("reading_raw") or {}).get("display_text") or "")
    emotion_quote = html.escape((demos.get("emotion_flat") or {}).get("display_text") or "")
    ready_count = sum(1 for v in demos.values() if v.get("has_audio"))
    status_note = (
        "聴きたいボタンをタップすると、BGMなしの素の声で再生されます。"
        if ready_count == 4
        else "音声サンプルを準備中です（下のテキスト比較はご覧いただけます）。"
    )

    return f"""<div class="demo-lab-wrap" id="tts-demo-lab">
          <div class="demo-lab-head">
            <h3>🧪 声の聴き比べ体験ラボ（BGMなし・素の声で比較）</h3>
            <span class="demo-exp-badge">小春ボイス実演 × 2実験</span>
          </div>
          <p class="demo-lab-sub">
            特別対談の実験コーナーと同じ音声を、<strong>BGMなしの素の声</strong>でその場ですぐ聴き比べできます。「A → B 連続で聴き比べる」ボタンなら、0.7秒の間をはさんで違いを体感できます。
          </p>
          <audio id="tech-demo-audio" preload="none"></audio>
          <div class="demo-status-bar" id="demo-status-bar" aria-live="polite">{html.escape(status_note)}</div>

          <div class="demo-exp-card">
            <div class="demo-exp-head">
              <div class="demo-exp-title">
                <span class="demo-exp-badge">実験①</span>
                <span>難読地名・英略語の「かな開き」あり／なし</span>
              </div>
              <button type="button" class="demo-ab-btn" data-demo-pair="reading" data-default-label="▶ A → B 連続で聴き比べる">▶ A → B 連続で聴き比べる</button>
            </div>
            <div class="demo-quote-box"><strong>共通の画面表示テキスト</strong>{reading_quote}</div>
            <div class="demo-pair-grid">
              {_clip_card(
                  "reading_raw",
                  "A：かな開きなし",
                  "▶ Aを聴く",
                  "難読の「平櫛田中」や英略語「XRAIN / WGS84」をそのまま渡した状態です。読みが揺れたり不自然になったりしやすくなります。",
                  recommended=False,
              )}
              {_clip_card(
                  "reading_opt",
                  "B：難読のみかな開き（本番仕様）",
                  "▶ Bを聴く",
                  "通常の漢字は残しつつ、難読地名と英略語だけをピンポイントで開くことで、正確な発音と自然なイントネーションを両立します。",
                  recommended=True,
              )}
            </div>
          </div>

          <div class="demo-exp-card">
            <div class="demo-exp-head">
              <div class="demo-exp-title">
                <span class="demo-exp-badge">実験②</span>
                <span>感情表現（タグ＆英語演技指示）のあり／なし</span>
              </div>
              <button type="button" class="demo-ab-btn" data-demo-pair="emotion" data-default-label="▶ A → B 連続で聴き比べる">▶ A → B 連続で聴き比べる</button>
            </div>
            <div class="demo-quote-box"><strong>共通の画面表示テキスト</strong>{emotion_quote}</div>
            <div class="demo-pair-grid">
              {_clip_card(
                  "emotion_flat",
                  "A：感情表現なし（フラット）",
                  "▶ Aを聴く",
                  "感情タグを抜き、抑揚のない棒読みの演技指示で出力した状態です。同じ声・同じセリフでも事務的に聞こえます。",
                  recommended=False,
                  show_style=True,
              )}
              {_clip_card(
                  "emotion_rich",
                  "B：感情タグ＆演技指示あり（本番仕様）",
                  "▶ Bを聴く",
                  "笑いタグ・短い間・情景入りの英語演技指示を組み合わせると、朝のラジオらしい温かさと臨場感が一気に生まれます。",
                  recommended=True,
                  show_style=True,
              )}
            </div>
          </div>

          <div class="demo-lab-footer">
            <span class="demo-point-note">※ 各サンプルは本編と同じ音声エンジン（Gemini 3.8 Flash TTS）・-16 LUFS正規化で生成しています。</span>
            <button type="button" class="demo-jump-talk-btn" id="btn-jump-demo-talk">🎧 対談本編の実験コーナー（前後トーク込み）を聴く ↑</button>
          </div>
        </div>"""


def render_tech_page(
    tech_bundle: dict[str, Any] | None,
    characters: dict[str, Any],
    themes: dict[str, Any],
    common_css: str,
    nav_html: str,
    safe_json_fn: Any,
    live_stats: dict[str, Any] | None = None,
    demo_clips: dict[str, dict[str, Any]] | None = None,
) -> str:
    """Render docs/tech.html with 7 chapters, 7 SVG diagrams, live metrics, demo lab, and Neon-san player."""
    stats = _normalize_live_stats(live_stats)
    demos = demo_clips or {}
    demos_js_payload = {
        k: {
            "src": str(v.get("src") or ""),
            "label": str(v.get("label") or ""),
            "has_audio": bool(v.get("has_audio")),
        }
        for k, v in demos.items()
    }
    demo_segment_start_sec: float | None = None

    if tech_bundle:
        ep = tech_bundle["episode"]
        mf = tech_bundle["manifest"]
        meta = ep["meta"]
        mf_meta = mf["meta"]
        neon_voice = (
            meta.get("voices", {}).get("guest", {}).get("gemini_voice")
            or ep.get("guest", {}).get("voice_name")
            or "Rasalgethi"
        )
        dur_fmt = mf_meta.get("total_duration_formatted", "27:30")
        dur_sec = mf_meta.get("total_duration_sec", 1700)
        for seg in mf.get("segments") or []:
            if seg.get("id") == "tts_live_demo":
                demo_segment_start_sec = float(seg.get("start_sec") or 0.0)
                break
        if mf_meta.get("estimated") or not tech_bundle["has_audio"]:
            dur_hint = f"推定尺 {dur_fmt}（収録準備中・読み上げ原稿公開中）"
        else:
            dur_hint = f"収録時間 {dur_fmt} ／ 小春×平蔵×ネオン"
        payload = {
            "has_audio": tech_bundle["has_audio"],
            "audio_src": f"audio/{meta['output_filename']}",
            "total_duration_sec": dur_sec,
            "total_duration_formatted": dur_fmt,
            "segments": mf["segments"],
            "demos": demos_js_payload,
            "demo_segment_start_sec": demo_segment_start_sec,
        }
    else:
        neon_voice = "Rasalgethi"
        dur_fmt = "27:30"
        dur_hint = "収録準備中"
        payload = {
            "has_audio": False,
            "audio_src": "audio/kodaira_radio_tech_talk_neon_v2.mp3",
            "total_duration_sec": 1700,
            "total_duration_formatted": "27:30",
            "segments": [],
            "demos": demos_js_payload,
            "demo_segment_start_sec": None,
        }

    stat_vars = {
        "EPISODE_COUNT": str(stats["episode_count"]),
        "SPOT_COUNT": str(stats["spot_count"]),
        "CATEGORY_COUNT": str(stats["category_count"]),
        "HIGH_COUNT": str(stats["high_patrol_count"]),
        "LOW_COUNT": str(stats["low_patrol_count"]),
        "DOSSIER_COUNT": str(stats["dossier_count"]),
        "PATROL_COUNT": str(stats["patrol_entry_count"]),
        "ART_COUNT": str(stats["illustration_count"]),
        "MAP_COUNT": str(stats["mapped_spot_count"]),
        "BANNER_COUNT": str(stats["weekly_banner_count"]),
        "CAST_INTRO_COUNT": str(stats["cast_intro_count"]),
        "KNOWLEDGE_COUNT": str(stats["knowledge_count"]),
    }

    svg1 = SVG_DIAGRAM_1.substitute(**stat_vars)
    svg2 = SVG_DIAGRAM_2.substitute(**stat_vars)
    svg3 = SVG_DIAGRAM_3.substitute(**stat_vars)
    svg6 = SVG_DIAGRAM_6.substitute(**stat_vars)
    svg7 = SVG_DIAGRAM_7.substitute(**stat_vars)

    return TECH_HTML_TEMPLATE.substitute(
        COMMON_CSS=common_css,
        TECH_CSS=TECH_CSS,
        NAV_HTML=nav_html,
        TECH_DUR_HINT=html.escape(dur_hint),
        TECH_DUR_FMT=html.escape(dur_fmt),
        SVG_DIAGRAM_1=svg1,
        SVG_DIAGRAM_2=svg2,
        SVG_DIAGRAM_3=svg3,
        SVG_DIAGRAM_4=SVG_DIAGRAM_4,
        SVG_DIAGRAM_5=SVG_DIAGRAM_5,
        SVG_DIAGRAM_6=svg6,
        SVG_DIAGRAM_7=svg7,
        TTS_DEMO_LAB_HTML=_build_demo_lab_html(demos),
        VOICE_ROWS_HTML=_build_voice_rows_html(characters, themes, neon_voice),
        PAYLOAD_JSON=safe_json_fn(payload),
        **stat_vars,
    )
