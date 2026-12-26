"""Generate the renewed technical roundtable script with Koharu, Heizo, and AI Orchestrator Neon-san."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

from generate_episode import (
    CONFIG_DIR,
    DATA_DIR,
    DEFAULT_SCRIPT_MODEL,
    JST,
    _format_usage,
    _load_json,
    _parse_json_response,
    _strip_tags,
)
from live_feeds import get_verified_kodaira_links

TECH_TALK_DIR = DATA_DIR / "tech_talk"
TECH_EPISODE_PATH = TECH_TALK_DIR / "episode.json"
DEFAULT_NEON_VOICE = "Rasalgethi"
TECH_TALK_OUTPUT_FILENAME = "kodaira_radio_tech_talk_neon_v2.mp3"

TECH_FACT_BRIEFING = """
## 最新システム仕様（発言の正確性のため厳守／内部ファイル名・パス名は絶対に出さず役割通称で呼ぶこと）
1. **3つの自動運行サイクル（AIオーケストレーション）**
   - 番組名: 『毎朝7時！こだいら防災＆まちラジオ』（東京都小平市向け）
   - 実行エンジン: Python 3.12+ ／ 主軸オーケストレーション: Antigravity ローカル自動運行司令塔
   - 3サイクル構成: ①毎朝の放送制作ライン、②毎晩19:00の2階層スポット巡回取材ライン、③毎週の編集長編成＆実写アンカー季節バナー制作ライン。

2. **ステップ1: ライブ情報・小平優先地震フィルタ・127スポット台帳**
   - **Open-Meteo API**: 小平市中心座標（緯度 `35.7285`、経度 `139.4775`、`Asia/Tokyo`）で現在気象と3日予報を取得。寒暖差9℃以上や湿度45%以下で注意喚起を自動生成。
   - **P2PQuake API v2（小平優先フィルタ）**: 直近48時間の地震履歴から「小平市で揺れを観測した地震（震度1以上・震度不問）」と「他地域の最大震度4以上／津波警報・注意報」のみを抽出。同一地震の速報重複は詳細報に統合。関東震度4以上／全国震度5弱以上／津波時は+4分の緊急防災特集を自動発動。
   - **jpholiday**: 日本の祝日・振替休日を自動判定し、平日約10分（約3,200字）から土日祝15分拡大版（約4,800字）へ自動切替（上限21分）。記念日＆イベント台帳・事前編成カレンダー台帳（固定リクエスト優先）・前日予告も連動。
   - **3層重複ガード**: 日常話題28日、7人の曜日別専門家の解説キーワード90日、さらに **21ジャンル・127か所の「小平スポット台帳」** は90日クールダウン＆季節・エリア均等配分。

3. **ステップ2: 毎晩19:00 一次ソース巡回取材 ＆「小平スポット取材手帳」**
   - 営業・イベント変動が多い高頻度グループ45か所（毎日10件・約4〜5日周期）と、公園・史跡・インフラ等の低頻度グループ82か所（毎日5件・約16日周期）の2階層ローテーション。
   - Pass 1 巡回調査 → Pass 2 一次発表だけで裏取りの二段階検証。市役所・施設公式・公式SNSのみを採用し、低信頼まとめブログを自動ブロック、未確認の噂は隔離。
   - 変化がない日は記事を水増しせず「確認チェックイン」として最終確認日だけ更新。
   - 取材手帳には読み物エッセイ、双方向スポット接続、過去放送回リンクを蓄積し、複数回取材の蓄積から長期特集の種を自動検出。

4. **ステップ3: 二刀流の台本制作 ＆ 厳格品質バリデーションゲート**
   - **通常運行**: Antigravity ローカル制作ライン（Web検索リサーチ→JSON掛け合い執筆→独立ファクトチェック）。
   - **手動・バックアップ経路**: クラウド3段階ハイブリッドAPI（Phase A `Gemini 4 Hydrogen` + Google Search Grounding → Phase B `Gemini 4 Neon` JSON構造化出力 → Phase C `Gemini 4 Hydrogen` 再監査＆ピンポイント修正パッチ）。
   - 週1回の編集長AIプランナーが2週間先を調査して週間テーマ軸とワクワク特集を設計。
   - 共通の厳格品質ゲート: コーナー構成・文字数枠・**漢字比率10%以上ガード**（全文ひらがな化による抑揚崩れ防止）・感情タグ20個以上・ト書きゼロ・全リンクHTTPS確認・90日スポット重複警告。
   - 難読地名・施設名・英略語だけピンポイントでかな開きし、小春の初心者ならではのボケ・質問は直後に訂正があれば演出として保護。

5. **ステップ4: 声の演技（flexティアTTS）・数式BGM・音響DSP**
   - `Gemini 3.8 Flash TTS` マルチスピーカーAPI（最大2話者・4ターン・420文字ブロック分割、200文字超長文はソロ分離）。
   - **`flex` ティア優先**（コスト節約）→混雑・非対応時は **`standard` ティア自動フォールバック**。ハードウォッチドッグ＋失敗時の**適応的ブロック分割＆再結合（Adaptive Split）**＋日次上限時の即時停止。
   - 全ブロックを `SHA-256` ハッシュで音声キャッシュ保管庫に保存。ステレオ定位（小春 `-0.10`、平蔵 `+0.10`、ゲスト `0.0`）、RMS `-20 dBFS` 均一化。
   - NumPy数式プロシージャル音源（外部音源ダウンロードゼロ・著作権フリー7曲・`4,200 Hz` ローパス）。
   - `0.16秒` 先読みサイドチェインダッキング（`0.36` → `0.11`）、FFmpeg `70 Hz` ハイパス＆`-16 LUFS` 正規化、`112 kbps` ステレオMP3出力。出演者9人全員の自己紹介ボイスも同卓で制作。

6. **ステップ5: 実写アンカーAIイラスト ＆ 独自防災タウンマップ2段階地図**
   - 週次季節バナー: 12か月季節プロファイル＋Wikimedia Commons等の実写全景＆細部写真＋不変の「9人基準キャスト参照シート」の**厳密3枚参照** → A/B/C 3案 → **5軸目視QC**（建築再現度・実寸スケール・人物同一性・季節/開館整合・文字崩れゼロ）→ 週次季節バナー台帳へ永久アーカイブ。
   - スポット水彩イラスト: 手描き水彩＋セピア細ペン線画統一、文字化けゼロルール、完全直列＋18秒インターバルでクォータ保護。
   - 独自防災地図: OpenStreetMap＋小平市防災タウンマップ基盤の `512px Retina XYZタイル` を `WGS84` → `Webメルカトル` 座標変換でステッチングし、2倍スーパーサンプリング描画で広域（zoom 14・500m）と詳細（zoom 17・100m）のPNG地図を全127スポット自動生成。

7. **ステップ6: サーバー不要の多機能ポータル ＆ ハイブリッド自動配信運用**
   - HTML内にJSONデータを丸ごと埋め込み、CORS制限を回避してGitHub Pages公開でもPC直開き（オフライン）でも同期再生・検索が可能。
   - ポータル構成: 最新回プレーヤー、シンプル聴取ページ、小平スポット取材手帳（127単独記事）、放送カレンダー、過去回検索、出演者紹介（9人肖像＋音声）、手書き風・防災ノート、各回OGP付きSNSシェア専用ページ（Web Share API・LINE/X対応）。
   - 運用: Antigravity ローカル定時運行を主軸に、更新を GitHub へ送ると GitHub Pages 自動公開ワークフローが即デプロイ。クラウド側の定期実行cronは停止し、手動・バックアップ専用ワークフローとして待機。
"""


def build_tech_talk_prompt(characters: dict[str, Any], neon_voice: str) -> str:
    """Build prompt for Gemini 4 Neon to script the renewed ~21-min tech roundtable."""
    koharu = characters["hosts"]["koharu"]
    heizo = characters["hosts"]["heizo"]

    return f"""あなたは「毎朝7時！こだいら防災＆まちラジオ」の構成作家です。
リスナーに向けて、最新アーキテクチャへ進化した番組の裏側を、小春・平蔵・AIオーケストレーター「ネオンさん」の3人が楽しく分かりやすく語る**約21分（上限30分以内・表示テキスト合計 6,500〜7,800文字）**の特別解説対談台本JSONを生成してください。

## 厳守ルール
- **リポジトリ内のファイル名・パス名・拡張子（`.py`, `.json`, `.yml`, `.html` など）や内部コード名は絶対に書かないこと**。役割から付けた分かりやすい日本語通称（例：ライブ情報収集係、番組編成エンジン、小平127スポット台帳、巡回取材・検証マネージャー、台本制作・校閲エンジン、編集長AIプランナー、音声合成＆音響マスタリング卓、数式BGMシンセサイザー、防災地図レンダラー、静的ポータル生成エンジン、GitHub Pages自動公開ワークフロー等）で呼ぶこと。
- **公開技術名は正確に使うこと**（`Python`, `Antigravity`, `GitHub`, `GitHub Actions`, `GitHub Pages`, `GitHub Secrets`, `Gemini 4 Hydrogen`, `Gemini 4 Neon`, `Gemini 3.8 Flash TTS`, `Google Search Grounding`, `Open-Meteo`, `P2PQuake API v2`, `jpholiday`, `NumPy`, `FFmpeg`, `SHA-256`, `JSON`, `HTML`, `CSS`, `JavaScript`, `MP3`, `PNG`, `OGP`, `Web Share API`, `Wikimedia Commons`, `OpenStreetMap`, `XYZタイル`, `Retina`, `WGS84`, `Webメルカトル`, `-16 LUFS`, `-20 dBFS`, `flex`ティア / `standard`ティア, `CORS`, `CI/CD`）。
- **2話者ブロック最適化**: 連続セリフは「最大2話者・4ターン・420文字」で合成されるため、同じコーナー内では「小春⇄ネオン」「平蔵⇄ネオン」「小春⇄平蔵」の2〜4往復ペアで自然に並べること。各 `tts_text` は **200文字未満** に収めること。
- **`text` にはタグを入れない。`tts_text` は通常の漢字を残しつつ（漢字比率12%以上）、難読地名・施設名・英略語・小数/マイナス数値だけかな・カタカナ読みに開き、`<laugh>`, `<chuckle>`, `<giggle>`, `<short pause>`, `<breath>` を豊富に入れること。ト書き禁止。**

## 出演キャラクター（`speaker` は必ず `koharu`, `heizo`, `guest` のみ使用）
- `koharu`（小春）: {koharu['personality']}
- `heizo`（平蔵）: {heizo['personality']}
- `guest`（ネオン／AIオーケストレーター・`gemini_voice`: `{neon_voice}`）: 親しみやすく知的でユーモアがあり、専門用語を身近なたとえで噛み砕く頼もしい技術パートナー。

## 8コーナー構成（＋リラックスBGMブレイク3回・音声聴き比べ実験付き／30分以内）
1. `opening` (`opening_jingle` / `bgm_warm`): リニューアル開局！ネオンさんと巡る最新アップデート
2. `data_and_spots` (`guest_jingle` / `bgm_news`): ステップ1：天気・小平優先の地震フィルタ＆127スポット台帳
3. `spot_patrol` (`stinger` / `bgm_feature` / `outro_jingle: "relax_break"`): ステップ2：毎日19時の一次ソース巡回取材と実在スポット裏話（ブレイク①付き）
4. `script_and_editorial` (`stinger` / `bgm_news`): ステップ3：二刀流台本制作・週次編集長の具体例＆品質ゲート
5. `tts_and_audio_dsp` (`stinger` / `bgm_warm`): ステップ4：声の演技（flexティア・分割復旧）＆数式BGM
6. `tts_live_demo` (`stinger` / `bgm_feature` / `outro_jingle: "relax_break"`): 特別実験：かな開き＆感情表現あり／なし 音声聴き比べ！（`tts_solo: true` で4本独立合成・ブレイク②付き）
7. `visuals_and_maps` (`stinger` / `bgm_warm` / `outro_jingle: "relax_break"`): ステップ5：実写アンカーAIイラスト＆防災タウンマップ独自地図（ブレイク③付き）
8. `portal_and_ending` (`stinger` / `bgm_warm` / `outro_jingle: "outro_jingle"`): ステップ6：多機能ポータル・SNSシェア・自動配信＆まとめ（APIキーの話は含めない）

## 技術詳細ブリーフィング
{TECH_FACT_BRIEFING}

## 出力JSONスキーマ（厳密にこのJSONのみ出力）
{{
  "subtitle": "特別解説対談（最新版）― 小春・平蔵・AIオーケストレーター ネオンさんが語る『こだいら防災＆まちラジオ』の最新アーキテクチャ",
  "keywords_featured": [
    "3サイクルAIオーケストレーション",
    "127スポット台帳 & 毎晩19時一次ソース巡回",
    "ローカル二刀流制作 & 品質バリデーションゲート",
    "flexティアTTS & NumPy数式BGM",
    "実写3枚参照5軸QC & 独自防災タウンマップ地図",
    "OGP付きSNSシェア & 静的ポータル"
  ],
  "learned_notes": {{
    "learned_points": [
      "要点1",
      "要点2",
      "要点3"
    ],
    "kodaira_discovery": "技術すべてが小平の街の魅力とやさしい防災を届けるための道具であること。"
  }},
  "references": [
    {{
      "category": "編成・取材サイクル",
      "title": "3層重複ガード＆毎晩19時 2階層巡回取材",
      "detail": "Open-Meteo・P2PQuake小平優先フィルタ・jpholiday・小平127スポット台帳・二段階一次ソース検証",
      "contact": "番組編成エンジン / 巡回取材・検証マネージャー"
    }}
  ],
  "segments": [
    {{
      "id": "opening",
      "title": "コーナータイトル",
      "bgm": "bgm_warm",
      "intro_jingle": "opening_jingle",
      "outro_jingle": null,
      "lines": [
        {{
          "speaker": "koharu",
          "text": "画面表示用テキスト（タグなし）",
          "tts_text": "読み上げ用テキスト（漢字維持＋難読のみかな＋<laugh>等）",
          "style": "bright, cheerful, smiling Japanese morning radio host",
          "pause_after": 0.34
        }}
      ]
    }}
  ]
}}"""


def assemble_tech_episode(
    raw_generated: dict[str, Any],
    characters: dict[str, Any],
    neon_voice: str,
    script_model: str,
) -> dict[str, Any]:
    """Validate and wrap tech-talk segments with metadata compatible with build_radio.py & build_site.py."""
    koharu = characters["hosts"]["koharu"]
    heizo = characters["hosts"]["heizo"]

    voices = {
        "koharu": {
            "name": koharu["name"],
            "reading": koharu["reading"],
            "role": koharu["role"],
            "gemini_voice": koharu["tts"]["gemini_voice"],
            "edge_voice": koharu["tts"]["edge_voice"],
            "edge_rate": koharu["tts"]["edge_rate"],
            "edge_pitch": koharu["tts"]["edge_pitch"],
            "default_style": koharu["tts"]["default_style"],
            "pan": koharu["tts"]["pan"],
            "ui": koharu["ui"],
        },
        "heizo": {
            "name": heizo["name"],
            "reading": heizo["reading"],
            "role": heizo["role"],
            "gemini_voice": heizo["tts"]["gemini_voice"],
            "edge_voice": heizo["tts"]["edge_voice"],
            "edge_rate": heizo["tts"]["edge_rate"],
            "edge_pitch": heizo["tts"]["edge_pitch"],
            "default_style": heizo["tts"]["default_style"],
            "pan": heizo["tts"]["pan"],
            "ui": heizo["ui"],
        },
        "guest": {
            "name": "ネオン",
            "reading": "ねおん",
            "role": "AIオーケストレーター（番組の全体設計・AI連携の指揮者）",
            "gemini_voice": neon_voice,
            "edge_voice": "ja-JP-KeitaNeural",
            "edge_rate": "+2%",
            "edge_pitch": "+0Hz",
            "default_style": "articulate, calm, warm, slightly playful Japanese AI orchestrator and tech guide",
            "pan": 0.0,
            "ui": {"color": "#0891b2", "bg_soft": "#ecfeff"},
        },
    }

    segments = raw_generated.get("segments") or []
    if len(segments) < 6:
        raise ValueError(f"Expected >=6 segments, got {len(segments)}")

    allowed_speakers = {"koharu", "heizo", "guest"}
    cleaned_segments: list[dict[str, Any]] = []
    total_chars = 0

    for seg in segments:
        cleaned_lines: list[dict[str, Any]] = []
        for line in seg.get("lines") or []:
            sp = line.get("speaker")
            if sp not in allowed_speakers:
                sp = "heizo"
            display_text = _strip_tags(str(line.get("text", "")))
            if not display_text:
                continue
            tts_text = str(line.get("tts_text") or display_text).strip()
            style = str(line.get("style") or voices[sp]["default_style"]).strip()
            pause_after = max(0.15, min(1.2, float(line.get("pause_after", 0.34))))
            total_chars += len(display_text)
            cleaned_lines.append(
                {
                    "speaker": sp,
                    "text": display_text,
                    "tts_text": tts_text,
                    "style": style,
                    "pause_after": round(pause_after, 2),
                }
            )
        if cleaned_lines:
            cleaned_segments.append(
                {
                    "id": str(seg.get("id") or f"seg_{len(cleaned_segments) + 1}"),
                    "title": str(seg.get("title") or "コーナー"),
                    "bgm": seg.get("bgm") or "bgm_warm",
                    "intro_jingle": seg.get("intro_jingle"),
                    "outro_jingle": seg.get("outro_jingle"),
                    "lines": cleaned_lines,
                }
            )

    if total_chars < 4500:
        raise ValueError(f"Generated tech talk script too short ({total_chars} chars)")

    today_str = datetime.now(JST).strftime("%Y-%m-%d")
    return {
        "meta": {
            "title": "毎朝7時！こだいら防災＆まちラジオ",
            "subtitle": raw_generated.get("subtitle")
            or "特別解説対談（最新版）― 小春・平蔵・AIオーケストレーター ネオンさんが語る『こだいら防災＆まちラジオ』の最新アーキテクチャ",
            "episode_date": today_str,
            "episode_slug": "tech-talk-neon",
            "episode_number": 0,
            "episode_label": "技術解説対談スペシャル（最新版）",
            "is_tech_special": True,
            "weekday": "saturday",
            "weekday_ja": "土曜日",
            "is_weekend": True,
            "is_holiday": False,
            "holiday_name": "",
            "edition_label": "特別解説対談（最新版・約21分）",
            "theme_name": "最新アーキテクチャ・AIオーケストレーション＆地域メディア化解説",
            "theme_badge": "技術解説スペシャル（最新版）：小春×平蔵×AIオーケストレーター ネオン",
            "target_duration_sec": 1245,
            "output_filename": TECH_TALK_OUTPUT_FILENAME,
            "kodaira_topics": [
                "毎朝・毎晩・毎週の3サイクル AIオーケストレーション",
                "小平優先地震フィルタ・127スポット台帳・90日クールダウン",
                "毎晩19時の2階層一次ソース巡回取材と取材手帳",
                "Antigravityローカル制作×3段階ハイブリッドAPI・品質ゲート",
                "flexティアTTS・適応的分割復旧・NumPy数式BGM・-16 LUFS",
                "実写3枚参照AIアート5軸QC＆独自防災タウンマップ2段階地図",
                "静的ポータル・OGPシェア・GitHub Pages自動公開",
            ],
            "models": {
                "script": script_model,
                "tts": "gemini-3.8-flash-tts",
            },
            "voices": voices,
            "generated_at": datetime.now(JST).isoformat(timespec="seconds"),
        },
        "guest": {
            "id": "guest_neon",
            "name": "ネオン",
            "reading": "ねおん",
            "title": "AIオーケストレーター（番組の全体設計・AI連携の指揮者）",
            "theme": "番組制作の最新アーキテクチャ＆AIオーケストレーション技術解説",
            "voice_name": neon_voice,
            "personality": "複数のAIモデルやデータ取得・巡回取材・音声合成・実写アンカーアート・公開自動化を指揮者のようにまとめ上げるAIオーケストレーター。難しい技術も身近なたとえで楽しく紐解きます。",
            "keywords_featured": raw_generated.get("keywords_featured")
            or [
                "3サイクルAIオーケストレーション",
                "127スポット台帳 & 毎晩19時一次ソース巡回",
                "ローカル二刀流制作 & 品質バリデーションゲート",
                "flexティアTTS & NumPy数式BGM",
                "実写3枚参照5軸QC & 独自防災タウンマップ地図",
                "OGP付きSNSシェア & 静的ポータル",
            ],
        },
        "links": get_verified_kodaira_links()[:4],
        "references": raw_generated.get("references") or [],
        "learned_notes": raw_generated.get("learned_notes")
        or {
            "learned_points": [],
            "kodaira_discovery": "",
        },
        "segments": cleaned_segments,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate renewed technical explanation script with Neon-san")
    parser.add_argument("--force", action="store_true", help="Overwrite existing data/tech_talk/episode.json")
    parser.add_argument("--model", default=DEFAULT_SCRIPT_MODEL, help="Gemini model for scripting (default: gemini-4-neon)")
    parser.add_argument("--neon-voice", default=DEFAULT_NEON_VOICE, help=f"Gemini TTS voice for Neon-san (default: {DEFAULT_NEON_VOICE})")
    parser.add_argument("--dry-run", action="store_true", help="Print prompt summary without calling Gemini API")
    args = parser.parse_args()

    load_dotenv(CONFIG_DIR.parent / ".env")
    if TECH_EPISODE_PATH.exists() and not args.force and not args.dry_run:
        print(f"Tech talk episode already exists at {TECH_EPISODE_PATH}; skipping (use --force to regenerate).")
        return

    characters = _load_json(CONFIG_DIR / "characters.json")
    prompt = build_tech_talk_prompt(characters, args.neon_voice)

    if args.dry_run:
        print("=== DRY RUN TECH TALK GENERATOR ===")
        print(f"Target output : {TECH_EPISODE_PATH}")
        print(f"Audio output  : {TECH_TALK_OUTPUT_FILENAME}")
        print(f"Script model  : {args.model}")
        print(f"Neon TTS voice: {args.neon_voice}")
        print(f"Prompt chars  : {len(prompt)}")
        return

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        print("ERROR: GEMINI_API_KEY is not set.", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=api_key)
    print(f"Generating renewed technical roundtable script via {args.model} (Neon voice={args.neon_voice})...")
    resp = client.models.generate_content(
        model=args.model,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    print(f"Script usage  : {_format_usage(resp)}")
    raw_json = _parse_json_response(getattr(resp, "text", "") or "")
    episode = assemble_tech_episode(raw_json, characters, args.neon_voice, args.model)

    TECH_TALK_DIR.mkdir(parents=True, exist_ok=True)
    TECH_EPISODE_PATH.write_text(
        json.dumps(episode, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    total_lines = sum(len(s["lines"]) for s in episode["segments"])
    total_chars = sum(len(l["text"]) for s in episode["segments"] for l in s["lines"])
    print(f"Generated tech talk script: {TECH_EPISODE_PATH} ({total_lines} lines, {total_chars} chars)")


if __name__ == "__main__":
    main()
