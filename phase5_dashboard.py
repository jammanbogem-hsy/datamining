"""
phase5_dashboard.py
— 스토리텔링 중심 대시보드 생성 + GitHub Pages 배포
— 누구나 이해할 수 있는 내러티브 구조
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import config
from logger import get_logger

log = get_logger("phase5")


HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{seed} 소셜 데이터 리포트</title>
<script src="https://cdn.jsdelivr.net/npm/echarts@5.5.0/dist/echarts.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/wordcloud@1.2.2/src/wordcloud2.js"></script>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:'Apple SD Gothic Neo','Malgun Gothic',sans-serif;background:#0a0f1e;color:#e2e8f0;min-height:100vh}}

/* ── Header ── */
.header{{background:linear-gradient(135deg,#1e3a5f,#0f2744);padding:40px 32px 32px;border-bottom:1px solid #1e3a5f}}
.header h1{{font-size:2rem;font-weight:800;color:#f8fafc;margin-bottom:8px}}
.header .meta{{color:#94a3b8;font-size:.9rem;display:flex;gap:20px;flex-wrap:wrap;margin-bottom:20px}}
.header .meta span{{display:flex;align-items:center;gap:6px}}
.source-badges{{display:flex;gap:8px;flex-wrap:wrap}}
.badge{{padding:4px 12px;border-radius:9999px;font-size:.75rem;font-weight:600;border:1px solid}}
.badge-naver{{background:rgba(3,199,90,.15);border-color:#03c75a;color:#03c75a}}
.badge-youtube{{background:rgba(255,0,0,.15);border-color:#ff4444;color:#ff4444}}
.badge-x{{background:rgba(255,255,255,.1);border-color:#aaa;color:#aaa}}

/* ── Story Banner ── */
.story-banner{{background:#1e293b;border-left:4px solid #38bdf8;padding:20px 24px;margin:24px 32px;border-radius:0 12px 12px 0;font-size:1rem;line-height:1.8;color:#cbd5e1}}
.story-banner strong{{color:#38bdf8}}

/* ── Layout ── */
.main{{padding:24px 32px;display:flex;flex-direction:column;gap:24px}}
.section-title{{font-size:.75rem;font-weight:700;color:#64748b;text-transform:uppercase;letter-spacing:.1em;margin-bottom:12px;display:flex;align-items:center;gap:8px}}
.section-title::after{{content:'';flex:1;height:1px;background:#1e293b}}

/* ── KPI ── */
.kpi-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}}
.kpi{{background:#1e293b;border-radius:12px;padding:20px;border:1px solid #334155;position:relative;overflow:hidden}}
.kpi::before{{content:'';position:absolute;top:0;left:0;right:0;height:3px}}
.kpi-blue::before{{background:#38bdf8}}
.kpi-green::before{{background:#34d399}}
.kpi-amber::before{{background:#fbbf24}}
.kpi-purple::before{{background:#a78bfa}}
.kpi-value{{font-size:2rem;font-weight:800;color:#f8fafc;line-height:1}}
.kpi-label{{font-size:.8rem;color:#64748b;margin-top:6px}}
.kpi-sub{{font-size:.75rem;color:#94a3b8;margin-top:4px}}

/* ── Chart boxes ── */
.card{{background:#1e293b;border-radius:12px;border:1px solid #334155;overflow:hidden}}
.card-header{{padding:16px 20px;border-bottom:1px solid #334155;display:flex;align-items:center;justify-content:space-between}}
.card-title{{font-size:.95rem;font-weight:600;color:#e2e8f0}}
.card-desc{{font-size:.78rem;color:#64748b;margin-top:2px}}
.card-body{{padding:20px}}
.chart{{width:100%;height:340px}}
.chart-lg{{width:100%;height:420px}}
.two-col{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}

/* ── Emotion words ── */
.emotion-section{{padding:0 20px 20px}}
.emotion-row{{display:flex;gap:16px;margin-top:8px;flex-wrap:wrap}}
.emotion-group{{flex:1;min-width:180px}}
.emotion-group h4{{font-size:.75rem;font-weight:600;margin-bottom:8px}}
.emotion-group.pos h4{{color:#34d399}}
.emotion-group.neg h4{{color:#f87171}}
.emotion-chips{{display:flex;flex-wrap:wrap;gap:6px}}
.chip{{padding:3px 10px;border-radius:9999px;font-size:.75rem;border:1px solid}}
.chip-pos{{background:rgba(52,211,153,.1);border-color:rgba(52,211,153,.4);color:#34d399}}
.chip-neg{{background:rgba(248,113,113,.1);border-color:rgba(248,113,113,.4);color:#f87171}}

/* ── Knowledge graph ── */
.graph-layout{{display:grid;grid-template-columns:1fr 340px;gap:0}}
.graph-area{{border-right:1px solid #334155}}
#chart-graph{{width:100%;height:520px}}
.graph-panel{{padding:20px;overflow-y:auto;max-height:520px}}
.graph-panel-default{{color:#64748b;font-size:.85rem;text-align:center;padding-top:40px;line-height:1.8}}
.graph-panel-default .icon{{font-size:2rem;margin-bottom:12px}}
.node-detail{{display:none}}
.node-detail.active{{display:block}}
.node-name{{font-size:1.1rem;font-weight:700;color:#f8fafc;margin-bottom:4px}}
.node-cluster{{font-size:.78rem;color:#94a3b8;margin-bottom:16px;padding-bottom:12px;border-bottom:1px solid #334155}}
.detail-section{{margin-bottom:16px}}
.detail-label{{font-size:.7rem;font-weight:700;text-transform:uppercase;letter-spacing:.05em;color:#64748b;margin-bottom:8px}}
.related-chips{{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px}}
.related-chip{{padding:3px 10px;border-radius:9999px;font-size:.75rem;background:#0f172a;border:1px solid #334155;color:#94a3b8;cursor:pointer}}
.related-chip:hover{{border-color:#38bdf8;color:#38bdf8}}
.sample-text{{background:#0f172a;border-radius:8px;padding:10px 12px;font-size:.8rem;color:#cbd5e1;line-height:1.6;margin-bottom:6px;border-left:3px solid #334155}}

/* ── Spike reports ── */
.spike-list{{display:flex;flex-direction:column;gap:12px}}
.spike-card{{background:#0f172a;border-radius:8px;padding:16px;border-left:4px solid #f59e0b}}
.spike-date{{font-weight:700;color:#f59e0b;font-size:.85rem;margin-bottom:4px}}
.spike-trigger{{font-size:1rem;font-weight:600;color:#f8fafc;margin-bottom:8px}}
.spike-explain{{font-size:.85rem;color:#94a3b8;line-height:1.6;margin-bottom:10px}}
.spike-keywords{{display:flex;gap:6px;flex-wrap:wrap}}
.spike-kw{{padding:2px 8px;border-radius:9999px;font-size:.72rem;background:#1e293b;border:1px solid #334155;color:#94a3b8}}

/* ── Source breakdown ── */
.source-bar{{display:flex;height:8px;border-radius:9999px;overflow:hidden;margin:8px 0}}
.source-legend{{display:flex;gap:16px;font-size:.78rem;color:#94a3b8;margin-top:6px}}
.source-dot{{width:8px;height:8px;border-radius:50%;display:inline-block;margin-right:4px}}

/* ── Modal ── */
.modal-overlay{{position:fixed;inset:0;background:rgba(0,0,0,.7);z-index:1000;display:none;align-items:center;justify-content:center}}
.modal-overlay.active{{display:flex}}
.modal-box{{background:#1e293b;border-radius:16px;width:min(700px,95vw);max-height:80vh;overflow:hidden;display:flex;flex-direction:column;border:1px solid #334155}}
.modal-header{{padding:16px 20px;border-bottom:1px solid #334155;display:flex;justify-content:space-between;align-items:center}}
.modal-title{{font-size:1rem;font-weight:700;color:#f8fafc}}
.modal-close{{cursor:pointer;color:#64748b;font-size:1.2rem;background:none;border:none}}
.modal-body{{overflow-y:auto;padding:16px;flex:1}}
.modal-item{{background:#0f172a;border-radius:8px;padding:12px;margin-bottom:8px;border-left:3px solid #334155}}
.modal-item-meta{{font-size:.72rem;margin-bottom:6px;display:flex;gap:8px}}
.modal-item-text{{font-size:.85rem;color:#cbd5e1;line-height:1.6}}

/* ── Spike outlier ── */
.extreme-spike{{border-left-color:#ef4444 !important}}
.extreme-badge{{background:#ef4444;color:#fff;font-size:.68rem;padding:2px 8px;border-radius:9999px;font-weight:700;margin-left:8px}}

/* ── Insight card ── */
.insight-card{{background:linear-gradient(135deg,#1e3a5f,#0f2744);border:1px solid #2563eb;border-radius:12px;padding:20px;margin-bottom:16px}}
.insight-title{{font-size:.85rem;font-weight:700;color:#60a5fa;margin-bottom:12px}}
.insight-item{{font-size:.82rem;color:#cbd5e1;line-height:1.7;padding-left:12px;border-left:2px solid #3b82f6;margin-bottom:8px}}

/* ── Word cloud ── */
.wc-toggle-btn{{font-size:.72rem;padding:4px 10px;border-radius:6px;border:1px solid #334155;background:#0f172a;color:#94a3b8;cursor:pointer}}
.wc-toggle-btn:hover{{border-color:#38bdf8;color:#38bdf8}}
#wc-canvas-wrap{{display:none;width:100%;height:280px;position:relative}}

footer{{text-align:center;color:#334155;font-size:.72rem;padding:24px;border-top:1px solid #1e293b;margin-top:8px}}

@media(max-width:900px){{
  .two-col{{grid-template-columns:1fr}}
  .graph-layout{{grid-template-columns:1fr}}
  .graph-panel{{max-height:300px;border-top:1px solid #334155}}
  .header{{padding:24px 16px}}
  .main{{padding:16px}}
}}
</style>
</head>
<body>

<!-- ── HEADER ── -->
<div class="header">
  <h1>"{seed}" 소셜 데이터 분석 리포트</h1>
  <div class="meta">
    <span>📅 수집기간: {date_range}</span>
    <span>🔍 분석일: {today}</span>
    <span>📊 총 {total_count:,}건</span>
  </div>
  <div class="source-badges">
    {source_badges}
  </div>
</div>

<!-- ── STORY BANNER ── -->
<div class="story-banner" id="story-text">
  {story_html}
</div>

<div class="main">

  <!-- KPI -->
  <div>
    <div class="section-title">핵심 지표</div>
    <div class="kpi-grid">
      <div class="kpi kpi-blue">
        <div class="kpi-value" id="kpi-total">{total_count:,}</div>
        <div class="kpi-label">총 수집 건수</div>
        <div class="kpi-sub">네이버 뉴스 + YouTube 댓글</div>
      </div>
      <div class="kpi kpi-green">
        <div class="kpi-value" id="kpi-pos">—</div>
        <div class="kpi-label">평균 긍정 비율</div>
        <div class="kpi-sub">전체 군집 평균</div>
      </div>
      <div class="kpi kpi-amber">
        <div class="kpi-value" id="kpi-spikes">—</div>
        <div class="kpi-label">폭증 감지 일수</div>
        <div class="kpi-sub">이동평균 2배 초과 기준</div>
      </div>
      <div class="kpi kpi-purple">
        <div class="kpi-value" id="kpi-clusters">—</div>
        <div class="kpi-label">주요 의견 군집</div>
        <div class="kpi-sub">Gemini AI 분석</div>
      </div>
    </div>
  </div>

  <!-- 시계열 -->
  <div class="card">
    <div class="card-header">
      <div>
        <div class="card-title">📈 일별 언급량 동향</div>
        <div class="card-desc">날짜별 실제 발행/게시 데이터 기준 — 수집량이 아닌 원본 날짜로 집계</div>
      </div>
    </div>
    <div class="card-body">
      <!-- 출처별 비율 바 -->
      <div style="margin-bottom:16px">
        <div style="font-size:.78rem;color:#64748b;margin-bottom:4px">출처 구성</div>
        <div class="source-bar" id="source-bar"></div>
        <div class="source-legend" id="source-legend"></div>
      </div>
      <div id="chart-ts" class="chart-lg"></div>
    </div>
  </div>

  <!-- 감정 분석 + 군집 -->
  <div class="two-col">
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">😊 군집별 감정 분석</div>
          <div class="card-desc">실제 텍스트에서 추출한 감정 표현 포함</div>
        </div>
        <button class="wc-toggle-btn" id="wc-btn" onclick="toggleWordCloud()">☁️ 워드클라우드</button>
      </div>
      <div class="card-body" style="padding-bottom:0">
        <div id="chart-sentiment" class="chart" style="height:280px"></div>
        <div id="wc-canvas-wrap">
          <canvas id="wc-canvas"></canvas>
        </div>
      </div>
      <div class="emotion-section" id="emotion-words"></div>
    </div>
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">🔵 의견 군집 분포</div>
          <div class="card-desc">어떤 주제로 대화가 나뉘었나 (클릭하면 관련 텍스트 확인)</div>
        </div>
      </div>
      <div class="card-body">
        <div id="chart-pie" class="chart" style="height:280px"></div>
        <div id="cluster-stories" style="margin-top:16px;display:flex;flex-direction:column;gap:8px"></div>
      </div>
    </div>
  </div>

  <!-- 지식 그래프 -->
  <div class="card">
    <div class="card-header">
      <div>
        <div class="card-title">🕸️ 키워드 관계 지식 그래프</div>
        <div class="card-desc">노드를 클릭하면 연결된 키워드와 관련 내용을 오른쪽에서 확인할 수 있어요</div>
      </div>
    </div>
    <div class="graph-layout">
      <div class="graph-area">
        <div id="chart-graph"></div>
      </div>
      <div class="graph-panel">
        <div class="graph-panel-default" id="graph-default">
          <div class="icon">👆</div>
          <strong style="color:#94a3b8;display:block;margin-bottom:8px">노드를 클릭해보세요</strong>
          키워드를 클릭하면<br>연결된 키워드와<br>관련 내용을 볼 수 있어요
        </div>
        <div class="node-detail" id="node-detail">
          <div class="node-name" id="nd-name"></div>
          <div class="node-cluster" id="nd-cluster"></div>
          <div class="detail-section">
            <div class="detail-label">연결된 키워드</div>
            <div class="related-chips" id="nd-related"></div>
          </div>
          <div class="detail-section">
            <div class="detail-label">실제 수집 텍스트</div>
            <div id="nd-samples"></div>
          </div>
          <div class="detail-section" id="nd-emotion-section">
            <div class="detail-label">감정 표현</div>
            <div id="nd-emotions"></div>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- 폭증 분석 -->
  <div class="card" id="spike-section" style="display:none">
    <div class="card-header">
      <div>
        <div class="card-title">⚡ 언급 폭증 원인 분석</div>
        <div class="card-desc">이동평균 대비 2배 이상 급증한 날의 결정적 원인</div>
      </div>
    </div>
    <div class="card-body">
      <div class="spike-list" id="spike-list"></div>
    </div>
  </div>

</div>

<footer>분석 엔진: Grok API (쿼리 확장) + Gemini {gemini_model} (텍스트 분석) | 데이터 출처: 네이버 뉴스, YouTube | {today}</footer>

<!-- ── MODAL ── -->
<div class="modal-overlay" id="modal-overlay" onclick="closeModal()">
  <div class="modal-box" onclick="event.stopPropagation()">
    <div class="modal-header">
      <span class="modal-title" id="modal-title"></span>
      <button class="modal-close" onclick="closeModal()">✕</button>
    </div>
    <div class="modal-body" id="modal-body"></div>
  </div>
</div>

<script>
// ────────────────────────────────────────────────────────────────────────────
// DATA
// ────────────────────────────────────────────────────────────────────────────
const CLUSTER_DATA    = {cluster_json};
const SPIKE_DATA      = {spike_json};
const KEYWORD_TEXTS   = {keyword_texts_json};
const DATALAB_TREND   = {datalab_json};
const EMOTION_TEXTS   = {emotion_texts_json};
const CLUSTER_TEXTS   = {cluster_texts_json};
const COLORS = ['#38bdf8','#a78bfa','#34d399','#fbbf24','#f87171'];

// ────────────────────────────────────────────────────────────────────────────
// Universal modal
// ────────────────────────────────────────────────────────────────────────────
function openModal(title, items) {{
  document.getElementById('modal-title').textContent = title;
  const body = document.getElementById('modal-body');
  const PLAT_COLOR = {{'네이버 뉴스':'#03c75a','YouTube 댓글':'#ff4444'}};
  body.innerHTML = items.length ? items.map(t => `
    <div class="modal-item" style="border-left-color:${{PLAT_COLOR[t.platform]||'#334155'}}">
      <div class="modal-item-meta">
        <span style="color:${{PLAT_COLOR[t.platform]||'#64748b'}};font-weight:600">${{t.platform}}</span>
        <span style="color:#475569">${{t.date}}</span>
        ${{t.sentiment==='positive' ? '<span style="color:#34d399">긍정</span>' : t.sentiment==='negative' ? '<span style="color:#f87171">부정</span>' : ''}}
      </div>
      <div class="modal-item-text">${{t.text}}</div>
    </div>`).join('') : '<div style="color:#475569;text-align:center;padding:40px">관련 텍스트가 없어요</div>';
  document.getElementById('modal-overlay').classList.add('active');
}}

function closeModal() {{ document.getElementById('modal-overlay').classList.remove('active'); }}

// Emotion chip click
window.showEmotionTexts = (word, sentiment) => {{
  const items = EMOTION_TEXTS[word] || [];
  openModal(`"${{word}}" 관련 실제 텍스트 (${{items.length}}건)`, items);
}};

// ────────────────────────────────────────────────────────────────────────────
// Word cloud toggle
// ────────────────────────────────────────────────────────────────────────────
window.toggleWordCloud = () => {{
  const barWrap = document.getElementById('chart-sentiment');
  const wcWrap  = document.getElementById('wc-canvas-wrap');
  const btn     = document.getElementById('wc-btn');
  if (wcWrap.style.display === 'none' || !wcWrap.style.display) {{
    const clusters = CLUSTER_DATA.clusters || [];
    const wordMap = {{}};
    clusters.forEach(c => {{
      (c.keywords||[]).forEach(kw => {{ wordMap[kw] = (wordMap[kw]||0) + 3; }});
      (c.positive_emotion_words||[]).forEach(w => {{ wordMap[w] = (wordMap[w]||0) + 2; }});
      (c.negative_emotion_words||[]).forEach(w => {{ wordMap[w] = (wordMap[w]||0) + 1; }});
    }});
    (CLUSTER_DATA.edges||[]).forEach(e => {{
      wordMap[e.source] = (wordMap[e.source]||0) + (e.weight||1);
      wordMap[e.target] = (wordMap[e.target]||0) + (e.weight||1)*0.5;
    }});
    const wordList = Object.entries(wordMap).sort((a,b)=>b[1]-a[1]).slice(0,60);

    const canvas = document.getElementById('wc-canvas');
    canvas.width  = wcWrap.clientWidth || 600;
    canvas.height = 280;
    WordCloud(canvas, {{
      list: wordList,
      gridSize: 8,
      weightFactor: 12,
      fontFamily: 'Apple SD Gothic Neo, sans-serif',
      color: () => ['#38bdf8','#a78bfa','#34d399','#fbbf24','#f87171'][Math.floor(Math.random()*5)],
      backgroundColor: 'transparent',
      rotateRatio: 0.3,
    }});

    barWrap.style.display = 'none';
    wcWrap.style.display  = 'block';
    btn.textContent = '📊 바 차트 보기';
  }} else {{
    barWrap.style.display = 'block';
    wcWrap.style.display  = 'none';
    btn.textContent = '☁️ 워드클라우드';
  }}
}};

// ────────────────────────────────────────────────────────────────────────────
// KPIs
// ────────────────────────────────────────────────────────────────────────────
(function() {{
  const clusters = CLUSTER_DATA.clusters || [];
  const avgPos = clusters.length
    ? (clusters.reduce((s,c) => s + (c.positive_ratio||0), 0) / clusters.length * 100).toFixed(1)
    : 0;
  document.getElementById('kpi-pos').textContent = avgPos + '%';
  document.getElementById('kpi-spikes').textContent = (SPIKE_DATA.spike_dates||[]).length + '일';
  document.getElementById('kpi-clusters').textContent = clusters.length + '개';
}})();

// ────────────────────────────────────────────────────────────────────────────
// Source bar
// ────────────────────────────────────────────────────────────────────────────
(function() {{
  const stats = CLUSTER_DATA.source_stats || {{}};
  const total = Object.values(stats).reduce((a,b) => a+b, 0);
  if (!total) return;

  const palette = {{'naver_news':'#03c75a','youtube_comment':'#ff4444','x_post':'#aaaaaa'}};
  const labels  = {{'naver_news':'네이버 뉴스','youtube_comment':'YouTube 댓글','x_post':'X(트위터)'}};

  const bar = document.getElementById('source-bar');
  const leg = document.getElementById('source-legend');

  Object.entries(stats).forEach(([k,v]) => {{
    const pct = (v/total*100).toFixed(1);
    const seg = document.createElement('div');
    seg.style.cssText = `flex:${{pct}};background:${{palette[k]||'#64748b'}};transition:flex .5s`;
    seg.title = `${{labels[k]||k}}: ${{v}}건 (${{pct}}%)`;
    bar.appendChild(seg);

    const item = document.createElement('span');
    item.innerHTML = `<span class="source-dot" style="background:${{palette[k]||'#64748b'}}"></span>${{labels[k]||k}} ${{v.toLocaleString()}}건 (${{pct}}%)`;
    leg.appendChild(item);
  }});
}})();

// ────────────────────────────────────────────────────────────────────────────
// Time-series (날짜별 실제 발행 기준)
// ────────────────────────────────────────────────────────────────────────────
(function() {{
  const ts = SPIKE_DATA.timeseries || [];
  const spikeDates = new Set(SPIKE_DATA.spike_dates || []);
  const dates  = ts.map(d => d.date);
  const counts = ts.map(d => d.count);

  // 출처별 시계열
  const bySource = SPIKE_DATA.timeseries_by_source || {{}};
  const sourceColors = {{'naver_news':'#03c75a','youtube_comment':'#ff4444','x_post':'#aaaaaa'}};
  const sourceLabels = {{'naver_news':'네이버 뉴스','youtube_comment':'YouTube 댓글','x_post':'X'}};

  const markPoints = ts
    .filter(d => spikeDates.has(d.date))
    .map(d => {{
      const report = (SPIKE_DATA.spike_reports||[]).find(r => r.date === d.date);
      return {{
        coord: [d.date, d.count],
        value: '⚡',
        symbolSize: 40,
        itemStyle: {{color:'#f59e0b'}},
        label: {{show:true, formatter:'⚡', fontSize:16}},
        tooltip: {{ formatter: report ? `${{d.date}}<br><b>${{report.trigger}}</b>` : d.date }}
      }};
    }});

  // 이동평균 선
  const window3 = 3;
  const movAvg = counts.map((_, i) => {{
    const slice = counts.slice(Math.max(0, i-window3+1), i+1);
    return +(slice.reduce((a,b)=>a+b,0)/slice.length).toFixed(1);
  }});

  // DataLab 검색어 트렌드 (있으면 보조 y축으로 표시)
  const dlDates  = DATALAB_TREND.map(d => d.period);
  const dlRatios = DATALAB_TREND.map(d => d.ratio);
  const hasDataLab = dlDates.length > 0;

  const legendData = ['전체 언급량','이동평균(3일)'];
  if (hasDataLab) legendData.push('네이버 검색 관심도');

  const series = [
    {{
      name:'전체 언급량', type:'bar',
      data: counts,
      itemStyle: {{
        color: (params) => spikeDates.has(dates[params.dataIndex]) ? '#f59e0b' : '#38bdf8',
        borderRadius: [4,4,0,0]
      }},
      markPoint: {{ data: markPoints }},
      barMaxWidth: 40,
      yAxisIndex: 0,
    }},
    {{
      name:'이동평균(3일)', type:'line', data: movAvg,
      lineStyle: {{color:'#a78bfa', type:'dashed', width:2}},
      itemStyle: {{color:'#a78bfa'}}, symbol:'none', smooth:true,
      yAxisIndex: 0,
    }},
    ...(hasDataLab ? [{{
      name:'네이버 검색 관심도', type:'line',
      data: dlDates.map(d => {{
        const idx = dates.indexOf(d);
        return idx >= 0 ? dlRatios[dlDates.indexOf(d)] : null;
      }}),
      lineStyle: {{color:'#fb923c', width:2}},
      itemStyle: {{color:'#fb923c'}}, symbol:'circle', symbolSize:4,
      smooth:true, yAxisIndex:1,
      tooltip: {{valueFormatter: v => v != null ? v + ' (지수)' : '-'}}
    }}] : [])
  ];

  const yAxes = [
    {{type:'value', name:'건수', nameTextStyle:{{color:'#64748b'}}, axisLabel:{{color:'#94a3b8'}}, splitLine:{{lineStyle:{{color:'#1e3a5f'}}}}}},
    ...(hasDataLab ? [{{
      type:'value', name:'관심도', nameTextStyle:{{color:'#fb923c'}},
      axisLabel:{{color:'#fb923c', formatter:'{{value}}'}},
      splitLine:{{show:false}}, min:0, max:100,
    }}] : [])
  ];

  const chart = echarts.init(document.getElementById('chart-ts'));
  chart.setOption({{
    backgroundColor:'transparent',
    tooltip:{{
      trigger:'axis', backgroundColor:'#1e293b', borderColor:'#334155',
      textStyle:{{color:'#e2e8f0'}},
      formatter: (params) => {{
        const date = params[0].axisValue;
        const report = (SPIKE_DATA.spike_reports||[]).find(r=>r.date===date);
        let s = `<b>${{date}}</b><br>`;
        params.forEach(p => {{
          if (p.value != null) s += `${{p.marker}}${{p.seriesName}}: <b>${{p.value}}</b>${{p.seriesName.includes('관심도') ? '' : '건'}}<br>`;
        }});
        if (report) s += `<div style="margin-top:6px;color:#f59e0b;font-size:12px">⚡ ${{report.trigger}}</div>`;
        return s;
      }}
    }},
    legend:{{data:legendData, textStyle:{{color:'#94a3b8'}}, top:0}},
    grid:{{top:40, bottom:40, left:50, right: hasDataLab ? 60 : 20, containLabel:true}},
    xAxis:{{type:'category', data:dates, axisLabel:{{color:'#94a3b8', rotate:dates.length>15?30:0}}, axisLine:{{lineStyle:{{color:'#334155'}}}}}},
    yAxis: yAxes,
    series
  }});
  window.addEventListener('resize', ()=>chart.resize());
}})();

// ────────────────────────────────────────────────────────────────────────────
// Sentiment bar + Emotion words
// ────────────────────────────────────────────────────────────────────────────
(function() {{
  const clusters = CLUSTER_DATA.clusters || [];
  const labels = clusters.map(c => c.label);
  const pos    = clusters.map(c => +(c.positive_ratio*100).toFixed(1));
  const neg    = clusters.map(c => +(c.negative_ratio*100).toFixed(1));

  const chart = echarts.init(document.getElementById('chart-sentiment'));
  chart.setOption({{
    backgroundColor:'transparent',
    tooltip:{{
      trigger:'axis', backgroundColor:'#1e293b', borderColor:'#334155',
      textStyle:{{color:'#e2e8f0'}},
      formatter: (params) => {{
        const ci = params[0].dataIndex;
        const c  = clusters[ci];
        const posWords = (c.positive_emotion_words||[]).join(', ') || '—';
        const negWords = (c.negative_emotion_words||[]).join(', ') || '—';
        return `<b>${{c.label}}</b><br>
          긍정 ${{pos[ci]}}% | 부정 ${{neg[ci]}}%<br>
          <span style="color:#34d399">긍정어: ${{posWords}}</span><br>
          <span style="color:#f87171">부정어: ${{negWords}}</span>`;
      }}
    }},
    legend:{{data:['긍정','부정'], textStyle:{{color:'#94a3b8'}}, top:0}},
    grid:{{top:30, left:20, right:20, bottom:10, containLabel:true}},
    xAxis:{{type:'value', max:100, axisLabel:{{color:'#94a3b8', formatter:'{{value}}%'}}, splitLine:{{lineStyle:{{color:'#1e3a5f'}}}}}},
    yAxis:{{type:'category', data:labels, axisLabel:{{color:'#e2e8f0', width:100, overflow:'truncate'}}}},
    series:[
      {{name:'긍정', type:'bar', stack:'s', data:pos, itemStyle:{{color:'#34d399', borderRadius:[4,0,0,4]}}}},
      {{name:'부정', type:'bar', stack:'s', data:neg, itemStyle:{{color:'#f87171', borderRadius:[0,4,4,0]}}}}
    ]
  }});
  window.addEventListener('resize',()=>chart.resize());

  // Emotion word chips per cluster (clickable)
  const container = document.getElementById('emotion-words');
  clusters.forEach((c, i) => {{
    const row = document.createElement('div');
    row.style.cssText = 'margin-bottom:14px;padding-bottom:14px;border-bottom:1px solid #0f172a';
    const posW = (c.positive_emotion_words||[]).map(w=>`<span class="chip chip-pos" style="cursor:pointer" onclick="showEmotionTexts('${{w}}','positive')">${{w}}</span>`).join('');
    const negW = (c.negative_emotion_words||[]).map(w=>`<span class="chip chip-neg" style="cursor:pointer" onclick="showEmotionTexts('${{w}}','negative')">${{w}}</span>`).join('');
    row.innerHTML = `
      <div style="font-size:.8rem;font-weight:600;color:${{COLORS[i%COLORS.length]}};margin-bottom:6px">${{c.label}}</div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <div><div style="font-size:.7rem;color:#34d399;margin-bottom:4px">긍정 표현</div><div class="emotion-chips">${{posW||'<span style="color:#475569;font-size:.75rem">없음</span>'}}</div></div>
        <div><div style="font-size:.7rem;color:#f87171;margin-bottom:4px">부정 표현</div><div class="emotion-chips">${{negW||'<span style="color:#475569;font-size:.75rem">없음</span>'}}</div></div>
      </div>`;
    container.appendChild(row);
  }});
}})();

// ────────────────────────────────────────────────────────────────────────────
// Pie + cluster stories
// ────────────────────────────────────────────────────────────────────────────
(function() {{
  const clusters = CLUSTER_DATA.clusters || [];
  const pieData  = clusters.map((c,i) => ({{
    name: c.label,
    value: Math.round((c.positive_ratio + c.negative_ratio) * 100),
    itemStyle: {{color: COLORS[i%COLORS.length]}}
  }}));

  const chart = echarts.init(document.getElementById('chart-pie'));
  chart.setOption({{
    backgroundColor:'transparent',
    tooltip:{{trigger:'item', backgroundColor:'#1e293b', borderColor:'#334155', textStyle:{{color:'#e2e8f0'}}, formatter:'{{b}}<br>{{d}}%'}},
    legend:{{orient:'vertical', right:0, textStyle:{{color:'#94a3b8', fontSize:11}}}},
    series:[{{
      type:'pie', radius:['38%','68%'], center:['38%','50%'],
      data: pieData, label:{{show:false}},
      emphasis:{{itemStyle:{{shadowBlur:10,shadowColor:'rgba(0,0,0,.5)'}}}}
    }}]
  }});
  window.addEventListener('resize',()=>chart.resize());

  // Pie click → modal
  chart.on('click', (params) => {{
    const label = params.name;
    const items = CLUSTER_TEXTS[label] || [];
    openModal(`"${{label}}" 관련 대화 (${{items.length}}건)`, items);
  }});

  // Per-cluster mini-story
  const stContainer = document.getElementById('cluster-stories');
  clusters.forEach((c,i) => {{
    const div = document.createElement('div');
    div.style.cssText = `background:#0f172a;border-radius:8px;padding:10px 12px;border-left:3px solid ${{COLORS[i%COLORS.length]}}`;
    const posEmoji = c.positive_ratio >= 0.5 ? '😊' : '😟';
    div.innerHTML = `
      <div style="font-size:.8rem;font-weight:600;color:${{COLORS[i%COLORS.length]}};margin-bottom:4px">${{posEmoji}} ${{c.label}}</div>
      <div style="font-size:.75rem;color:#94a3b8;line-height:1.5">${{(c.sample_texts||[]).slice(0,1).join('')}}</div>`;
    stContainer.appendChild(div);
  }});
}})();

// ────────────────────────────────────────────────────────────────────────────
// Knowledge Graph (interactive)
// ────────────────────────────────────────────────────────────────────────────
(function() {{
  const edges    = CLUSTER_DATA.edges || [];
  const clusters = CLUSTER_DATA.clusters || [];

  // Build node map
  const nodeMap = {{}};
  const edgeMap = {{}}; // node → [connected nodes]

  edges.forEach(e => {{
    nodeMap[e.source] = nodeMap[e.source] || {{name:e.source, value:0, category:0}};
    nodeMap[e.target] = nodeMap[e.target] || {{name:e.target, value:0, category:0}};
    nodeMap[e.source].value += (e.weight||1);
    nodeMap[e.target].value += (e.weight||1)*0.5;
    if (!edgeMap[e.source]) edgeMap[e.source] = [];
    if (!edgeMap[e.target]) edgeMap[e.target] = [];
    edgeMap[e.source].push(e.target);
    edgeMap[e.target].push(e.source);
  }});

  // Assign cluster category
  const kwToCluster = {{}};
  clusters.forEach((c,ci) => {{
    (c.keywords||[]).forEach(kw => {{
      kwToCluster[kw] = ci;
      if (!nodeMap[kw]) nodeMap[kw] = {{name:kw, value:1, category:ci}};
      else nodeMap[kw].category = ci;
    }});
  }});

  const nodes = Object.values(nodeMap).map(n => ({{
    ...n,
    symbolSize: Math.min(55, Math.max(18, n.value * 4 + 18)),
    itemStyle: {{color: COLORS[n.category % COLORS.length]}}
  }}));
  const links = edges.map(e => ({{source:e.source, target:e.target, value:e.weight||1}}));
  const categories = clusters.map((c,i) => ({{name:c.label, itemStyle:{{color:COLORS[i%COLORS.length]}}}}));

  const chart = echarts.init(document.getElementById('chart-graph'));
  chart.setOption({{
    backgroundColor:'transparent',
    tooltip:{{
      trigger:'item', backgroundColor:'#1e293b', borderColor:'#334155',
      textStyle:{{color:'#e2e8f0'}},
      formatter: (p) => p.dataType==='node'
        ? `<b>${{p.name}}</b><br>연결 수: ${{(edgeMap[p.name]||[]).length}}개`
        : `${{p.data.source}} → ${{p.data.target}}`
    }},
    legend:{{data:categories.map(c=>c.name), textStyle:{{color:'#94a3b8',fontSize:11}}, top:6}},
    series:[{{
      type:'graph', layout:'force',
      data:nodes, links, categories,
      roam:true, draggable:true,
      label:{{show:true, position:'right', color:'#e2e8f0', fontSize:11}},
      lineStyle:{{color:'#334155', curveness:0.15, opacity:0.6}},
      force:{{repulsion:220, gravity:0.08, edgeLength:[60,180], layoutAnimation:true}},
      emphasis:{{
        focus:'adjacency',
        itemStyle:{{shadowBlur:12, shadowColor:'rgba(255,255,255,.2)'}},
        lineStyle:{{width:3, color:'#38bdf8'}}
      }}
    }}]
  }});

  // Click handler
  chart.on('click', {{dataType:'node'}}, (params) => {{
    const name    = params.name;
    const related = [...new Set(edgeMap[name]||[])];
    const ci      = kwToCluster[name] ?? nodeMap[name]?.category ?? 0;
    const cluster = clusters[ci] || {{}};

    // Highlight in graph
    chart.dispatchAction({{type:'focusNodeAdjacency', dataIndex: params.dataIndex}});

    // Update right panel
    document.getElementById('graph-default').style.display = 'none';
    const detail = document.getElementById('node-detail');
    detail.classList.add('active');

    document.getElementById('nd-name').textContent = name;
    document.getElementById('nd-cluster').textContent =
      `군집: ${{cluster.label || '미분류'}} · 연결 키워드 ${{related.length}}개`;

    // Related chips
    const relContainer = document.getElementById('nd-related');
    relContainer.innerHTML = related.length
      ? related.map(r => `<span class="related-chip" onclick="clickNode('${{r}}')">${{r}}</span>`).join('')
      : '<span style="color:#475569;font-size:.8rem">연결 없음</span>';

    // 실제 CSV 텍스트 (KEYWORD_TEXTS에서 조회)
    const samples = document.getElementById('nd-samples');
    const realTexts = KEYWORD_TEXTS[name] || [];
    if (realTexts.length) {{
      const PLAT_COLOR = {{'네이버 뉴스':'#03c75a','YouTube 댓글':'#ff4444','X(트위터)':'#aaaaaa'}};
      samples.innerHTML = realTexts.slice(0, 5).map(t => `
        <div class="sample-text">
          <span style="font-size:.68rem;color:${{PLAT_COLOR[t.platform]||'#64748b'}};font-weight:600;margin-right:6px">[${{t.platform}}]</span>
          <span style="color:#64748b;font-size:.68rem">${{t.date}}</span>
          <div style="margin-top:4px">${{t.text}}</div>
        </div>`).join('');
    }} else {{
      samples.innerHTML = '<div style="color:#475569;font-size:.8rem">해당 키워드가 포함된 텍스트가 없어요</div>';
    }}

    // Emotion words
    const posW = (cluster.positive_emotion_words||[]);
    const negW = (cluster.negative_emotion_words||[]);
    document.getElementById('nd-emotions').innerHTML =
      `<div style="margin-bottom:6px">${{posW.map(w=>`<span class="chip chip-pos">${{w}}</span>`).join(' ')||'—'}}</div>
       <div>${{negW.map(w=>`<span class="chip chip-neg">${{w}}</span>`).join(' ')||'—'}}</div>`;
  }});

  // Allow clicking related chips to navigate
  window.clickNode = (name) => {{
    const idx = nodes.findIndex(n=>n.name===name);
    if (idx>=0) chart.dispatchAction({{type:'click', dataIndex:idx, dataType:'node', seriesIndex:0}});
  }};

  window.addEventListener('resize',()=>chart.resize());
}})();

// ────────────────────────────────────────────────────────────────────────────
// Spike reports (with outlier highlighting + insight)
// ────────────────────────────────────────────────────────────────────────────
(function() {{
  const reports = SPIKE_DATA.spike_reports || [];
  const ts = SPIKE_DATA.timeseries || [];
  if (!reports.length) return;
  document.getElementById('spike-section').style.display = 'block';

  // Compute outliers from timeseries counts on spike dates
  const spikeCounts = reports.map(r => {{
    const t = ts.find(d=>d.date===r.date);
    return t ? t.count : 0;
  }});
  const mean = spikeCounts.reduce((a,b)=>a+b,0) / (spikeCounts.length||1);
  const std  = Math.sqrt(spikeCounts.reduce((a,b)=>a+(b-mean)**2,0) / (spikeCounts.length||1));
  const extremeThreshold = mean + 1.5*std;

  // Insight synthesis
  const triggers = reports.map(r=>r.trigger).filter(Boolean);
  const keywordsAll = reports.flatMap(r=>r.keywords||[]);
  const kwCount = {{}};
  keywordsAll.forEach(k => kwCount[k] = (kwCount[k]||0)+1);
  const topKw = Object.entries(kwCount).sort((a,b)=>b[1]-a[1]).slice(0,5).map(e=>e[0]);

  const insightCard = document.createElement('div');
  insightCard.className = 'insight-card';
  insightCard.innerHTML = `
    <div class="insight-title">🔍 폭증 패턴 종합 인사이트</div>
    <div class="insight-item">총 ${{reports.length}}번의 언급 폭증 중 ${{spikeCounts.filter(c=>c>extremeThreshold).length}}건이 극단적 폭증(이동평균 대비 현저히 높음)으로 분류됩니다.</div>
    <div class="insight-item">반복 등장 키워드: <strong style="color:#60a5fa">${{topKw.join(', ')}}</strong> — 이 키워드들이 폭증의 핵심 트리거입니다.</div>
    <div class="insight-item">주요 트리거 패턴: ${{triggers.slice(0,3).join(' / ')}}</div>`;
  document.getElementById('spike-list').appendChild(insightCard);

  reports.forEach((r, i) => {{
    const count = spikeCounts[i];
    const isExtreme = count > extremeThreshold;
    const div = document.createElement('div');
    div.className = 'spike-card' + (isExtreme ? ' extreme-spike' : '');
    div.innerHTML = `
      <div class="spike-date">📅 ${{r.date}} <span style="color:#94a3b8;font-size:.75rem">(${{count.toLocaleString()}}건)</span>
        ${{isExtreme ? '<span class="extreme-badge">극단적 폭증</span>' : ''}}</div>
      <div class="spike-trigger">⚡ ${{r.trigger}}</div>
      <div class="spike-explain">${{r.explanation}}</div>
      <div class="spike-keywords">${{(r.keywords||[]).map(k=>`<span class="spike-kw">${{k}}</span>`).join('')}}</div>`;
    document.getElementById('spike-list').appendChild(div);
  }});
}})();
</script>
</body>
</html>
"""


# ── Dashboard generator ───────────────────────────────────────────────────────

def _make_source_badges(source_stats: dict) -> str:
    labels = {
        "naver_news": ("네이버 뉴스", "badge-naver"),
        "youtube_comment": ("YouTube 댓글", "badge-youtube"),
        "x_post": ("X(트위터)", "badge-x"),
    }
    badges = []
    for k, v in source_stats.items():
        label, cls = labels.get(k, (k, "badge-x"))
        badges.append(f'<span class="badge {cls}">{label} {v:,}건</span>')
    return "".join(badges)


def _build_keyword_texts(nodes: list[str], max_per_kw: int = 8) -> dict:
    """
    CSV에서 각 키워드를 포함하는 실제 텍스트를 검색해 dict로 반환.
    YouTube 댓글은 query 컬럼 매칭도 fallback으로 포함.
    {keyword: [{"text": "...", "platform": "...", "date": "..."}]}
    """
    if not config.CSV_PATH.exists():
        return {}

    import pandas as pd
    df = pd.read_csv(config.CSV_PATH, dtype=str).fillna("")

    PLATFORM_LABELS = {
        "naver_news": "네이버 뉴스",
        "youtube_comment": "YouTube 댓글",
        "x_post": "X(트위터)",
    }

    result = {}
    for kw in nodes:
        kw_lower = kw.lower()

        # Primary: text content match
        mask_text = df["text"].str.lower().str.contains(kw_lower, regex=False, na=False)
        matched_text = df[mask_text].copy()

        # Fallback: query column match for YouTube comments
        seen_texts = set(matched_text["text"].tolist())
        if "query" in df.columns:
            mask_query = (
                df["platform"].str.lower().str.contains("youtube", na=False)
                & df["query"].str.lower().str.contains(kw_lower, regex=False, na=False)
                & ~df["text"].isin(list(seen_texts))
            )
            matched_query = df[mask_query]
            combined = pd.concat([matched_text, matched_query], ignore_index=True)
        else:
            combined = matched_text

        combined = combined.head(max_per_kw)
        result[kw] = [
            {
                "text": str(row["text"])[:200],
                "platform": PLATFORM_LABELS.get(str(row["platform"]), str(row["platform"])),
                "date": str(row["date"]),
            }
            for _, row in combined.iterrows()
        ]
    return result


def _build_emotion_texts(clusters: list, max_per_word: int = 6) -> dict:
    """
    각 감정 단어에 대해 CSV에서 해당 단어를 포함하는 실제 텍스트를 검색.
    {word: [{text, platform_label, date, sentiment}]}
    """
    if not config.CSV_PATH.exists():
        return {}

    import pandas as pd
    df = pd.read_csv(config.CSV_PATH, dtype=str).fillna("")

    PLATFORM_LABELS = {
        "naver_news": "네이버 뉴스",
        "youtube_comment": "YouTube 댓글",
        "x_post": "X(트위터)",
    }

    result = {}
    for cluster in clusters:
        pos_words = cluster.get("positive_emotion_words", [])
        neg_words = cluster.get("negative_emotion_words", [])
        for word in pos_words:
            if word in result:
                continue
            mask = df["text"].str.lower().str.contains(word.lower(), regex=False, na=False)
            matched = df[mask].head(max_per_word)
            result[word] = [
                {
                    "text": str(row["text"])[:200],
                    "platform": PLATFORM_LABELS.get(str(row["platform"]), str(row["platform"])),
                    "date": str(row["date"]),
                    "sentiment": "positive",
                }
                for _, row in matched.iterrows()
            ]
        for word in neg_words:
            if word in result:
                continue
            mask = df["text"].str.lower().str.contains(word.lower(), regex=False, na=False)
            matched = df[mask].head(max_per_word)
            result[word] = [
                {
                    "text": str(row["text"])[:200],
                    "platform": PLATFORM_LABELS.get(str(row["platform"]), str(row["platform"])),
                    "date": str(row["date"]),
                    "sentiment": "negative",
                }
                for _, row in matched.iterrows()
            ]
    return result


def _build_cluster_texts(clusters: list, max_per_cluster: int = 20) -> dict:
    """
    각 군집 레이블에 대해 군집 키워드 중 하나라도 포함하는 실제 텍스트를 검색.
    {cluster_label: [{text, platform_label, date}]}
    """
    if not config.CSV_PATH.exists():
        return {}

    import pandas as pd
    df = pd.read_csv(config.CSV_PATH, dtype=str).fillna("")

    PLATFORM_LABELS = {
        "naver_news": "네이버 뉴스",
        "youtube_comment": "YouTube 댓글",
        "x_post": "X(트위터)",
    }

    result = {}
    for cluster in clusters:
        label = cluster.get("label", "")
        keywords = cluster.get("keywords", [])
        if not keywords:
            result[label] = []
            continue

        # Build OR mask: any keyword present in text
        mask = None
        for kw in keywords:
            kw_mask = df["text"].str.lower().str.contains(kw.lower(), regex=False, na=False)
            mask = kw_mask if mask is None else (mask | kw_mask)

        matched = df[mask].drop_duplicates(subset=["text"]).head(max_per_cluster)  # type: ignore[arg-type]
        result[label] = [
            {
                "text": str(row["text"])[:200],
                "platform": PLATFORM_LABELS.get(str(row["platform"]), str(row["platform"])),
                "date": str(row["date"]),
            }
            for _, row in matched.iterrows()
        ]
    return result


def generate_dashboard(
    seed: str,
    cluster_result: dict,
    spike_result: dict,
    date_range: str = "",
) -> Path:
    import datetime

    today = datetime.date.today().isoformat()
    total = spike_result.get("total_collected", 0)
    source_stats = cluster_result.get("source_stats", {})

    story_raw = cluster_result.get("story", cluster_result.get("summary", ""))
    story_html = f"<strong>📖 리포트 요약</strong> &nbsp; {story_raw}" if story_raw else ""
    source_badges = _make_source_badges(source_stats) if source_stats else ""

    # 지식그래프 노드 목록 추출 → 실제 CSV 텍스트 검색
    edges = cluster_result.get("edges", [])
    clusters = cluster_result.get("clusters", [])
    all_nodes: set[str] = set()
    for e in edges:
        all_nodes.add(e["source"])
        all_nodes.add(e["target"])
    for c in clusters:
        all_nodes.update(c.get("keywords", []))
    keyword_texts = _build_keyword_texts(list(all_nodes))
    log.info(f"Built keyword_texts for {len(keyword_texts)} nodes")

    emotion_texts = _build_emotion_texts(clusters)
    log.info(f"Built emotion_texts for {len(emotion_texts)} words")

    cluster_texts = _build_cluster_texts(clusters)
    log.info(f"Built cluster_texts for {len(cluster_texts)} clusters")

    # DataLab 트렌드 로드 (있으면)
    datalab_path = config.DATA_DIR / "datalab_trend.json"
    datalab_trend = []
    if datalab_path.exists():
        with open(datalab_path, encoding="utf-8") as f:
            datalab_trend = json.load(f)

    html = HTML_TEMPLATE.format(
        seed=seed,
        today=today,
        date_range=date_range or "전체 기간",
        total_count=total,
        story_html=story_html,
        source_badges=source_badges,
        gemini_model=config.GEMINI_MODEL,
        cluster_json=json.dumps(cluster_result, ensure_ascii=False),
        spike_json=json.dumps(spike_result, ensure_ascii=False),
        keyword_texts_json=json.dumps(keyword_texts, ensure_ascii=False),
        datalab_json=json.dumps(datalab_trend, ensure_ascii=False),
        emotion_texts_json=json.dumps(emotion_texts, ensure_ascii=False),
        cluster_texts_json=json.dumps(cluster_texts, ensure_ascii=False),
    )

    config.DASHBOARD_DIR.mkdir(exist_ok=True)
    out_path = config.DASHBOARD_DIR / "index.html"
    out_path.write_text(html, encoding="utf-8")
    log.info(f"Dashboard generated: {out_path}")
    return out_path


# ── Git / GitHub Pages deployment ─────────────────────────────────────────────

def _run(cmd: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    log.debug(f"$ {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True)
    if check and result.returncode != 0:
        raise RuntimeError(
            f"Command failed: {' '.join(cmd)}\n"
            f"STDOUT: {result.stdout}\nSTDERR: {result.stderr}"
        )
    return result


def deploy_to_github_pages(seed: str, dashboard_dir: Path) -> str:
    if not config.GITHUB_TOKEN or not config.GITHUB_USERNAME:
        raise EnvironmentError("GITHUB_TOKEN and GITHUB_USERNAME must be set.")

    import shutil
    repo_name = re.sub(r"[^a-zA-Z0-9가-힣]+", "-", seed).strip("-").lower()
    remote_url = (
        f"https://{config.GITHUB_USERNAME}:{config.GITHUB_TOKEN}"
        f"@github.com/{config.GITHUB_USERNAME}/{repo_name}.git"
    )
    pages_url = f"https://{config.GITHUB_USERNAME}.github.io/{repo_name}"
    log.info(f"Deploying to GitHub Pages: {pages_url}")

    git_dir = dashboard_dir / ".git"
    if git_dir.exists():
        shutil.rmtree(git_dir)

    _run(["git", "init"], cwd=dashboard_dir)
    _run(["git", "checkout", "-b", "gh-pages"], cwd=dashboard_dir)
    _run(["git", "config", "user.email", "pipeline@datamining.local"], cwd=dashboard_dir)
    _run(["git", "config", "user.name", "DataMining Pipeline"], cwd=dashboard_dir)
    _run(["git", "add", "."], cwd=dashboard_dir)
    _run(["git", "commit", "-m", f"Deploy dashboard: {seed}"], cwd=dashboard_dir)
    _run(["git", "remote", "add", "origin", remote_url], cwd=dashboard_dir)
    _run(["git", "push", "--force", "origin", "gh-pages"], cwd=dashboard_dir)

    log.info(f"Deploy complete! URL: {pages_url}")
    return pages_url


def run_phase5(
    seed: str,
    cluster_result: dict,
    spike_result: dict,
    date_range: str = "",
) -> str:
    dashboard_path = generate_dashboard(seed, cluster_result, spike_result, date_range)

    if config.GITHUB_TOKEN and config.GITHUB_USERNAME:
        try:
            return deploy_to_github_pages(seed, config.DASHBOARD_DIR)
        except Exception as exc:
            log.error(f"GitHub Pages deployment failed: {exc}")
            return f"file://{dashboard_path.resolve()}"
    else:
        log.warning("GitHub credentials not set — skipping deployment.")
        return f"file://{dashboard_path.resolve()}"


if __name__ == "__main__":
    cluster_path = config.DATA_DIR / "clustering_result.json"
    spike_path   = config.DATA_DIR / "spike_result.json"
    if not cluster_path.exists() or not spike_path.exists():
        print("Run phase3 and phase4 first.")
        sys.exit(1)

    seed = sys.argv[1] if len(sys.argv) > 1 else "bts"
    with open(cluster_path, encoding="utf-8") as f:
        cluster_result = json.load(f)
    with open(spike_path, encoding="utf-8") as f:
        spike_result = json.load(f)

    url = run_phase5(seed, cluster_result, spike_result)
    print(f"\n✅ Dashboard URL: {url}")
