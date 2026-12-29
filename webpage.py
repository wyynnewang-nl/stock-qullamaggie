"""把每日扫描结果生成一个单文件网页：reports/latest.html（+ 按日期存档）。"""
from __future__ import annotations

import html
import json
from datetime import date, timedelta
from string import Template

import pandas as pd

import climate
import noise
import market

PAGE = Template("""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>今日动量股</title>
<style>
:root {
  --bg: #f6f5f1; --card: #ffffff; --ink: #1d1d1b; --muted: #6b6a65; --line: #e4e2db;
  --up: #12805c; --down: #c23b32; --up-bg: #e3f3ec; --down-bg: #fbe7e5;
  --amber: #a86400; --amber-bg: #fdf0d9; --accent: #1f4fd1;
  --orange: #c2570c; --orange-bg: #fde6d3;
  --sun: #9a6200; --sun-bg: #fdf1cf; --rain: #3f5f80; --rain-bg: #e2eaf3;
  --storm: #b42318; --storm-bg: #fbe1dd; --snow: #3b55a0; --snow-bg: #e3e8f8;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #141412; --card: #1e1e1b; --ink: #ecebe6; --muted: #9c9a93; --line: #2f2e2a;
    --up: #4cc794; --down: #f0776d; --up-bg: #163a2b; --down-bg: #43201d;
    --amber: #f2b45a; --amber-bg: #3c2c12; --accent: #8aa8ff;
    --orange: #f7944f; --orange-bg: #44250f;
    --sun: #f2c46b; --sun-bg: #3a2e10; --rain: #a3bedb; --rain-bg: #1d2a38;
    --storm: #f28b80; --storm-bg: #45201c; --snow: #aebdf0; --snow-bg: #1e2542;
  }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink);
  font: 15px/1.55 -apple-system, BlinkMacSystemFont, "PingFang SC", "Helvetica Neue", sans-serif; }
main { max-width: 1360px; margin: 0 auto; padding: 28px 16px 48px; }
header h1 { font-size: 26px; margin: 0 0 4px; letter-spacing: -0.01em; }
header p { margin: 0; color: var(--muted); font-size: 13px; }
header.top { display: flex; justify-content: space-between; align-items: flex-end; gap: 16px; flex-wrap: wrap; }
.clock { text-align: right; }
.clock-label { font-size: 12px; color: var(--muted); margin-bottom: 6px; }
.clock.open .clock-label { color: var(--up); font-weight: 600; }
.flip { display: inline-flex; align-items: center; gap: 3px; perspective: 300px;
  font: 600 19px/1 "SF Mono", ui-monospace, Menlo, Consolas, monospace; }
.flip .d { position: relative; width: 21px; height: 29px; line-height: 29px; text-align: center;
  background: linear-gradient(#232323 50%, #1a1a1a 50%); color: #f2f1ec; border-radius: 4px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, .25), inset 0 0 0 1px rgba(255, 255, 255, .05); }
.flip .d::after { content: ""; position: absolute; left: 0; right: 0; top: 50%; height: 1px; background: rgba(0, 0, 0, .6); }
.flip .d.tick { animation: flip .3s ease-out; transform-origin: 50% 50%; }
@keyframes flip { from { transform: rotateX(-75deg); opacity: .5; } to { transform: none; opacity: 1; } }
@media (prefers-reduced-motion: reduce) { .flip .d.tick { animation: none; } }
.flip .sep { color: var(--muted); padding: 0 1px; }
.flip .unit { font: 500 12px/1 -apple-system, "PingFang SC", sans-serif; color: var(--muted); margin: 0 5px 0 3px; }
.clock-sub { font-size: 12px; color: var(--muted); margin-top: 6px; }
@media (max-width: 720px) { .clock { text-align: left; } }
h2 { font-size: 17px; margin: 36px 0 12px; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 20px; }

.verdict { display: flex; gap: 18px; align-items: flex-start; margin-top: 20px; }
.verdict .badge { flex: none; font-size: 15px; font-weight: 700; padding: 10px 16px; border-radius: 999px; white-space: nowrap; }
.s-fast .badge, .s-go .badge { background: var(--up-bg); color: var(--up); }
.s-caution .badge { background: var(--amber-bg); color: var(--amber); }
.s-wait .badge { background: var(--down-bg); color: var(--down); }
.verdict p { margin: 0; }
.verdict .why { margin-top: 10px; color: var(--muted); font-size: 13.5px; }

.idx { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-top: 12px; }
.idx .card { padding: 16px; }
.idx .top { display: flex; justify-content: space-between; align-items: baseline; }
.idx .sym { font-weight: 700; }
.idx .nm { color: var(--muted); font-size: 12px; }
.idx .px { font-variant-numeric: tabular-nums; font-size: 20px; font-weight: 600; margin: 6px 0 10px; }
.chips { display: flex; gap: 6px; flex-wrap: wrap; }
.chip { font-size: 12px; padding: 2px 8px; border-radius: 6px; font-variant-numeric: tabular-nums; }
.chip.y { background: var(--up-bg); color: var(--up); }
.chip.n { background: var(--down-bg); color: var(--down); }
.breadth { margin-top: 12px; font-size: 13px; color: var(--muted); }

table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
th { text-align: right; font-size: 12px; font-weight: 600; color: var(--muted); padding: 0 10px 10px; border-bottom: 1px solid var(--line); white-space: nowrap; }
td { text-align: right; padding: 12px 10px; border-bottom: 1px solid var(--line); white-space: nowrap; }
th:nth-child(-n+2), td:nth-child(-n+2) { text-align: left; }
th.c, td.c { text-align: center; }
tr:last-child td { border-bottom: 0; }
.rank { color: var(--muted); width: 28px; }
.name a { color: var(--ink); font-weight: 650; text-decoration: none; }
td.name { white-space: normal; min-width: 180px; max-width: 320px; }
.tbl-scroll { overflow-x: auto; }
.name a:hover { color: var(--accent); }
.name .tk { display: inline-block; margin-left: 6px; font-size: 12px; font-weight: 600; color: var(--accent); }
.name .co { display: block; color: var(--muted); font-size: 12.5px; white-space: normal; max-width: 260px; }
.name .ind { display: block; font-size: 12px; color: var(--muted); white-space: normal; max-width: 300px; margin-top: 2px; }
.name .ind a { display: inline-block; font-size: 11.5px; font-weight: 650; color: var(--accent); text-decoration: none;
  background: var(--bg); border: 1px solid var(--line); border-radius: 6px; padding: 0 6px; margin-right: 4px; }
.name .ind a:hover, .name .ind a:focus-visible { border-color: var(--accent); outline: none; }
.pos { color: var(--up); } .neg { color: var(--down); }
.sub { display: block; font-size: 12px; color: var(--muted); }
.ma { display: inline-block; width: 22px; height: 22px; line-height: 22px; border-radius: 50%; font-size: 12px; font-weight: 700; }
.ma.y { background: var(--up-bg); color: var(--up); }
.ma.n { background: var(--down-bg); color: var(--down); }
td.act { padding-left: 4px; }
.adr-hi { font-weight: 650; }
.earn-soon { color: var(--down); font-weight: 650; }
.flags { display: block; margin-top: 3px; }
.fl { display: inline-block; font-size: 11px; font-weight: 650; padding: 0 6px; border-radius: 6px; margin: 2px 4px 0 0; cursor: help; }
.fl.g { background: var(--up-bg); color: var(--up); } .fl.a { background: var(--amber-bg); color: var(--amber); }
.fl.r { background: var(--down-bg); color: var(--down); } .fl.m { background: var(--bg); color: var(--muted); }
.alert-banner.amber { background: var(--amber-bg); color: var(--amber); }
details.fund { margin-top: 10px; }
details.fund > summary { cursor: pointer; font-weight: 650; padding: 4px 0; }
details.fund table td, details.fund table th { white-space: nowrap; }
details.fund .wa { color: var(--amber); font-weight: 650; }
details.fund .mu { color: var(--muted); }
details.fund .note a { color: var(--accent); }
.chk { font-weight: 650; }
.chk.g { color: var(--up); } .chk.a { color: var(--amber); } .chk.r { color: var(--down); } .chk.m { color: var(--muted); font-weight: 400; }
th.bk { color: var(--accent); }
.note a, .manual a { color: var(--accent); }
th[title] { cursor: help; text-decoration: underline dotted; text-underline-offset: 3px; }
.view { display: inline-block; font-size: 13px; font-weight: 600; color: var(--accent); text-decoration: none;
  border: 1px solid var(--line); border-radius: 8px; padding: 5px 11px; background: var(--card); }
.view:hover, .view:focus-visible { border-color: var(--accent); background: var(--accent); color: var(--card); outline: none; }
.note { margin-top: 14px; font-size: 12.5px; color: var(--muted); }
footer { margin-top: 32px; font-size: 12px; color: var(--muted); }
.toc { display: flex; flex-wrap: wrap; gap: 6px; margin: 16px 0 0; }
.toc a { font-size: 13px; font-weight: 650; color: var(--ink); text-decoration: none; background: var(--card);
  border: 1px solid var(--line); border-radius: 999px; padding: 4px 12px; }
.toc a:hover, .toc a:focus-visible { border-color: var(--accent); color: var(--accent); outline: none; }
.grp-title { display: flex; align-items: center; gap: 12px; margin: 44px 0 4px; padding-top: 16px; border-top: 2px solid var(--line);
  scroll-margin-top: 12px; }
.grp-title .gn { flex: none; width: 30px; height: 30px; border-radius: 50%; background: var(--ink); color: var(--card);
  font-weight: 800; display: grid; place-items: center; font-size: 15px; }
.grp-title h2 { margin: 0; font-size: 20px; }
.grp-title .small { font-size: 12.5px; color: var(--muted); }

.foot-links { display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 10px; }
.foot-links a { font-size: 13px; font-weight: 650; color: var(--accent); text-decoration: none; background: var(--card);
  border: 1px solid var(--line); border-radius: 999px; padding: 5px 12px; }
.foot-links a:hover, .foot-links a:focus-visible { border-color: var(--accent); background: var(--accent); color: var(--card); outline: none; }

.amber { color: var(--amber); }
.hdr-links { margin-top: 10px !important; }
.journal-btn { display: inline-block; font-size: 13px; font-weight: 650; color: var(--accent); text-decoration: none; background: var(--card);
  border: 1px solid var(--line); border-radius: 999px; padding: 5px 12px; }
.journal-btn:hover, .journal-btn:focus-visible { border-color: var(--accent); background: var(--accent); color: var(--card); outline: none; }


.baro { margin-top: 20px; }
.baro-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap; margin-bottom: 14px; }
.baro-head h2 { margin: 0; font-size: 17px; }
.baro-now { font-size: 15px; }
.baro-now b { font-size: 17px; }
.baro-tag { display: inline-block; margin-left: 8px; font-size: 12px; font-weight: 700; padding: 2px 8px; border-radius: 6px; }
.baro-bar { display: flex; gap: 6px; align-items: stretch; }
.seg { position: relative; flex-basis: 0; min-width: 150px; border-radius: 10px; padding: 10px 12px 12px; border: 2px solid transparent; opacity: .72; }
.seg.cur { opacity: 1; box-shadow: 0 6px 18px rgba(0, 0, 0, .12); }
.seg-top { display: flex; justify-content: space-between; align-items: center; }
.seg-ic { font-size: 20px; line-height: 1; }
.seg-name { font-weight: 700; font-size: 14px; margin-top: 6px; }
.seg-tag { font-size: 12px; font-weight: 600; }
.seg-dur { font-size: 12.5px; margin-top: 6px; font-variant-numeric: tabular-nums; }
.seg-share { font-size: 12px; color: var(--muted); }
.seg-cur { position: absolute; top: -11px; left: 12px; font-size: 11.5px; font-weight: 700; padding: 1px 8px; border-radius: 999px; color: var(--card); }
.s1 .seg-tag, .seg.s1 .seg-name { color: var(--sun); } .seg.s1 { background: var(--sun-bg); } .seg.s1.cur { border-color: var(--sun); } .seg.s1 .seg-cur, .baro.s1 .baro-tag { background: var(--sun); color: var(--card); }
.s2 .seg-tag, .seg.s2 .seg-name { color: var(--rain); } .seg.s2 { background: var(--rain-bg); } .seg.s2.cur { border-color: var(--rain); } .seg.s2 .seg-cur, .baro.s2 .baro-tag { background: var(--rain); color: var(--card); }
.s3 .seg-tag, .seg.s3 .seg-name { color: var(--storm); } .seg.s3 { background: var(--storm-bg); } .seg.s3.cur { border-color: var(--storm); } .seg.s3 .seg-cur, .baro.s3 .baro-tag { background: var(--storm); color: var(--card); }
.s4 .seg-tag, .seg.s4 .seg-name { color: var(--snow); } .seg.s4 { background: var(--snow-bg); } .seg.s4.cur { border-color: var(--snow); } .seg.s4 .seg-cur, .baro.s4 .baro-tag { background: var(--snow); color: var(--card); }
.seg:nth-child(-n+2) .tip { left: 0; right: auto; }
.seg .tip-sm { width: min(360px, calc(100vw - 32px)); }
.baro-axis { margin: 8px 0 0; font-size: 12px; color: var(--muted); }
.baro-why { margin-top: 14px; font-size: 13px; }
.baro-why .ck { display: inline-block; margin: 3px 6px 3px 0; padding: 2px 8px; border-radius: 6px; font-variant-numeric: tabular-nums; }
.baro-why .ck.y { background: var(--up-bg); color: var(--up); }
.baro-why .ck.n { background: var(--bg); color: var(--muted); }
.baro-why .gap { color: var(--muted); margin: 4px 0 0; }
.baro-action { margin-top: 14px; padding: 14px 16px; border-radius: 10px; border-left: 5px solid var(--line); background: var(--bg); }
.baro.s1 .baro-action { border-left-color: var(--sun); } .baro.s2 .baro-action { border-left-color: var(--rain); }
.baro.s3 .baro-action { border-left-color: var(--storm); } .baro.s4 .baro-action { border-left-color: var(--snow); }
.baro-action h3 { margin: 0 0 6px; font-size: 14px; }
.baro-action ul { margin: 0; padding-left: 18px; }
.baro-action li { margin: 3px 0; }
@media (max-width: 720px) {
  .baro-bar { flex-direction: column; gap: 14px; }
  .seg { min-width: 0; flex-grow: 0 !important; }
  .seg .tip { left: 0; right: auto; }
}

.mac-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap; margin: 28px 0 0; }
.mac-head h2 { margin: 0; }
.mac-head .small { font-size: 12px; color: var(--muted); }
.gauge .grp { font-size: 11px; font-weight: 600; color: var(--muted); letter-spacing: .02em; }
.spark { position: relative; margin-top: 8px; height: 40px; cursor: crosshair; touch-action: none; }
.spark svg { display: block; width: 100%; height: 40px; overflow: visible; }
.spark .ln { fill: none; stroke: var(--accent); stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; }
.spark .gd { stroke: var(--muted); stroke-width: 1; stroke-dasharray: 3 3; opacity: .55; }
.spark .gl { font-size: 9px; fill: var(--muted); }
.spark .dot { position: absolute; width: 8px; height: 8px; margin: -4px 0 0 -4px; border-radius: 50%; background: var(--accent);
  box-shadow: 0 0 0 2px var(--card); pointer-events: none; display: none; }
.spark-cap { font-size: 11.5px; color: var(--muted); font-variant-numeric: tabular-nums; margin-top: 2px; min-height: 16px; }

.gauges { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 20px; }
.gauge { background: var(--card); border: 1px solid var(--line); border-left: 5px solid var(--line); border-radius: 12px; padding: 12px 14px; }
.gauge .g-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 13px; color: var(--muted); }
.gauge .g-val { font-size: 24px; font-weight: 700; font-variant-numeric: tabular-nums; margin: 4px 0 2px; }
.gauge .g-val small { font-size: 12px; font-weight: 500; color: var(--muted); margin-left: 4px; }
.gauge .g-lbl { font-size: 13px; font-weight: 650; }
.gauge .g-sub { font-size: 12px; color: var(--muted); margin-top: 2px; }
.gauge.green { border-left-color: var(--up); } .gauge.green .g-lbl { color: var(--up); }
.gauge.yellow { border-left-color: var(--amber); } .gauge.yellow .g-lbl { color: var(--amber); }
.gauge.orange { border-left-color: var(--orange); background: linear-gradient(90deg, var(--orange-bg), var(--card) 60%); } .gauge.orange .g-lbl { color: var(--orange); }
.gauge.red { border-left-color: var(--down); background: linear-gradient(90deg, var(--down-bg), var(--card) 60%); } .gauge.red .g-lbl { color: var(--down); }
.gauge:nth-child(-n+2) .tip { left: 0; right: auto; }
.gauge .tip-sm { width: min(340px, calc(100vw - 32px)); }

.manual { margin-top: 12px; padding: 0; }
.manual > summary { list-style: none; cursor: pointer; padding: 16px 20px; display: flex; gap: 12px; align-items: baseline; flex-wrap: wrap; }
.manual > summary::-webkit-details-marker { display: none; }
.manual > summary::before { content: "▸"; color: var(--muted); transition: transform .15s; }
.manual[open] > summary::before { transform: rotate(90deg); }
.manual > summary b { font-size: 15px; }
.manual > summary .flow { color: var(--muted); font-size: 13.5px; flex: 1; }
.detail-btn { flex: none; font: inherit; font-size: 13px; font-weight: 600; color: var(--accent); background: var(--card);
  border: 1px solid var(--line); border-radius: 999px; padding: 5px 12px; cursor: pointer; }
.detail-btn:hover, .detail-btn:focus-visible { border-color: var(--accent); outline: none; }
dialog.sell { width: min(760px, calc(100vw - 32px)); max-height: 86vh; padding: 0; border: 1px solid var(--line);
  border-radius: 14px; background: var(--card); color: var(--ink); box-shadow: 0 24px 60px rgba(0, 0, 0, .25); }
dialog.sell::backdrop { background: rgba(0, 0, 0, .45); }
.sell-head { position: sticky; top: 0; display: flex; justify-content: space-between; align-items: center; gap: 12px;
  padding: 16px 20px; background: var(--card); border-bottom: 1px solid var(--line); }
.sell-head h2 { margin: 0; font-size: 17px; }
.sell-close { font: inherit; font-size: 18px; line-height: 1; width: 32px; height: 32px; border-radius: 50%;
  border: 1px solid var(--line); background: var(--card); color: var(--muted); cursor: pointer; }
.sell-close:hover, .sell-close:focus-visible { color: var(--ink); border-color: var(--accent); outline: none; }
.sell-body { padding: 16px 20px 22px; font-size: 14px; line-height: 1.65; }
.sell-body .lead { margin: 0 0 14px; color: var(--muted); }
.sell-body h3 { font-size: 15px; margin: 18px 0 10px; }
.sell-step { border-left: 4px solid var(--line); padding: 2px 0 2px 14px; margin: 0 0 14px; }
.sell-step h4 { margin: 0 0 4px; font-size: 14.5px; }
.sell-step h4 .when { font-weight: 500; color: var(--muted); font-size: 13px; margin-left: 6px; }
.sell-step ul { margin: 0; padding-left: 18px; }
.sell-step li { margin: 2px 0; }
.sell-step.st1 { border-left-color: var(--down); } .sell-step.st2 { border-left-color: var(--amber); }
.sell-step.st3 { border-left-color: var(--up); } .sell-step.st4 { border-left-color: var(--accent); }
.sell-step.ex { border-left-color: var(--orange); }
.sell-step.sp { border-left-color: var(--muted); }
.sp-next { margin-top: 8px; display: flex; flex-wrap: wrap; gap: 6px; }
.sp-next span { font-size: 12.5px; padding: 2px 8px; border-radius: 6px; background: var(--amber-bg); color: var(--amber); font-variant-numeric: tabular-nums; }
.manual-body { padding: 0 20px 20px; display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
.manual-body h3 { font-size: 14px; margin: 0 0 8px; }
.manual-body ol, .manual-body ul { margin: 0; padding-left: 20px; font-size: 13.5px; }
.manual-body li { margin: 0 0 8px; }
.manual-body .full { grid-column: 1 / -1; }
.manual-body .now { display: block; font-size: 12.5px; font-weight: 600; margin-top: 3px; }
.now.up { color: var(--up); } .now.down { color: var(--down); } .now.amber { color: var(--amber); }
.formula { font-family: "SF Mono", ui-monospace, Menlo, monospace; font-size: 12.5px; background: var(--bg); border-radius: 6px; padding: 2px 6px; }
.calc { background: var(--bg); border-radius: 10px; padding: 14px; margin-top: 10px; }
.calc .row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
.calc label { font-size: 12px; color: var(--muted); display: block; }
.calc input { width: 100%; font: inherit; font-variant-numeric: tabular-nums; padding: 6px 8px; margin-top: 3px;
  border: 1px solid var(--line); border-radius: 8px; background: var(--card); color: var(--ink); }
.calc input:focus { outline: 2px solid var(--accent); outline-offset: -1px; }
.calc .out { margin-top: 10px; font-size: 14px; }
.calc .out b { font-size: 18px; font-variant-numeric: tabular-nums; }
@media (max-width: 720px) {
  .gauges { grid-template-columns: 1fr 1fr; }
  .gauge:nth-child(odd) .tip { left: 0; right: auto; }
  .gauge:nth-child(even) .tip { right: 0; left: auto; }
  .manual-body { grid-template-columns: 1fr; }
  .calc .row { grid-template-columns: 1fr 1fr; }
}.iron ol { margin: 0; padding-left: 22px; }
.iron li { margin: 0 0 10px; }
.iron li:last-child { margin-bottom: 0; }
.iron .now { display: block; margin-top: 4px; font-size: 13px; font-weight: 600; }
.iron .now.up { color: var(--up); } .iron .now.down { color: var(--down); } .iron .now.amber { color: var(--amber); }
.iron .sub { margin-top: 4px; }
.rule1 .badge { display: inline-block; font-size: 13px; font-weight: 700; padding: 6px 12px; border-radius: 999px; }
.rule1.up .badge { background: var(--up-bg); color: var(--up); }
.rule1.amber .badge { background: var(--amber-bg); color: var(--amber); }
.rule1.down .badge { background: var(--down-bg); color: var(--down); }
.lvl { font-weight: 650; }
.flag { display: inline-block; font-size: 12px; font-weight: 700; padding: 2px 8px; border-radius: 6px; margin-top: 3px; }
.flag.down { background: var(--down-bg); color: var(--down); }
.flag.up { background: var(--up-bg); color: var(--up); }
.flag.amber { background: var(--amber-bg); color: var(--amber); }
.why-line { display: block; color: var(--muted); font-size: 12px; white-space: normal; max-width: 300px; margin-top: 2px; }
tr.warn-row td { background: var(--down-bg); }
.alert-banner { margin-top: 20px; padding: 14px 18px; border-radius: 12px; background: var(--down-bg); color: var(--down);
  font-weight: 650; border: 1px solid var(--down); }
.alert-banner a { color: inherit; }
.deep-sum { display: flex; gap: 18px; align-items: flex-start; }
.deep-sum .badge { flex: none; font-size: 15px; font-weight: 700; padding: 10px 16px; border-radius: 999px; white-space: nowrap; }
.deep-sum.up .badge { background: var(--up-bg); color: var(--up); }
.deep-sum.amber .badge { background: var(--amber-bg); color: var(--amber); }
.deep-sum.down .badge { background: var(--down-bg); color: var(--down); }
.deep-sum p { margin: 0; }
.deep-sum .why { margin-top: 8px; color: var(--muted); font-size: 13.5px; }
.legend { margin-top: 12px; }
@media (max-width: 720px) { .deep-sum { flex-direction: column; gap: 12px; } .why-line { max-width: none; } }

.cb-wrap tr.more { display: none; }
.cb-wrap.all tr.more { display: table-row; }
tr.next-row td { background: var(--amber-bg); }
.bank { font-weight: 650; }
.chg-up { color: var(--down); font-weight: 650; }   /* 加息：对股市偏空 */
.chg-down { color: var(--up); font-weight: 650; }  /* 降息：对股市偏多 */
.cb-now { margin: -4px 0 12px; font-size: 13px; color: var(--muted); }
.cb-now b { color: var(--ink); }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 12px; }
.two h3 { font-size: 14px; margin: 0 0 10px; }
.ma-line { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; padding: 8px 0; border-bottom: 1px solid var(--line); }
.ma-line:last-of-type { border-bottom: 0; }
.ma-line .sym { font-weight: 700; min-width: 44px; }
.ma-line .px { font-variant-numeric: tabular-nums; font-weight: 600; min-width: 70px; }
.cuts { margin: 6px 0 14px; padding: 0; list-style: none; font-size: 13px; font-variant-numeric: tabular-nums; }
.cuts li { display: flex; justify-content: space-between; gap: 10px; padding: 4px 0; border-bottom: 1px dashed var(--line); }
.cuts li:last-child { border-bottom: 0; }
.cyc { font-size: 13px; color: var(--muted); margin: 0; }
@media (max-width: 720px) {
  .two { grid-template-columns: 1fr; }
  .cb-wrap.all tr.more { display: grid; }
}

.sec-head { display: flex; justify-content: space-between; align-items: center; margin: 36px 0 12px; }
.sec-head h2 { margin: 0; }
.tip-wrap { position: relative; }
.tip-btn { font: inherit; font-size: 13px; color: var(--accent); background: var(--card); border: 1px solid var(--line);
  border-radius: 999px; padding: 5px 12px; cursor: help; }
.tip-btn:hover, .tip-btn:focus-visible { border-color: var(--accent); outline: none; }
.tip { display: none; position: absolute; right: 0; top: calc(100% + 8px); z-index: 10;
  width: min(440px, calc(100vw - 32px)); max-height: 70vh; overflow-y: auto;
  background: var(--card); color: var(--ink); border: 1px solid var(--line); border-radius: 12px;
  padding: 16px 18px; font-size: 13px; line-height: 1.6; box-shadow: 0 12px 32px rgba(0, 0, 0, .14); }
.tip-wrap:hover .tip, .tip-wrap:focus-within .tip, .tip-wrap.open .tip { display: block; }
.tip::before { content: ""; position: absolute; top: -8px; left: 0; right: 0; height: 8px; } /* 鼠标移过去不断开 */
.info { display: inline-block; vertical-align: 1px; }
.info-btn { width: 16px; height: 16px; padding: 0; border-radius: 50%; border: 1px solid var(--muted); background: none;
  color: var(--muted); font: italic 700 10px/14px Georgia, serif; cursor: help; text-align: center; }
.info-btn:hover, .info-btn:focus-visible, .info.open .info-btn { border-color: var(--accent); color: var(--accent); outline: none; }
.tip-sm { width: min(300px, calc(100vw - 32px)); text-align: left; white-space: normal; font-weight: 400; color: var(--ink); }
.tip-sm .tl { display: block; margin-top: 6px; }
.mob-only { display: none; }
.tip h3 { font-size: 13px; margin: 0 0 6px; color: var(--muted); font-weight: 600; }
.tip h3:not(:first-child) { margin-top: 14px; }
.tip ol, .tip ul { margin: 0; padding-left: 18px; }
.tip li { margin: 3px 0; }
.tip-foot { margin: 12px 0 0; padding-top: 10px; border-top: 1px solid var(--line); color: var(--muted); }

@media (max-width: 720px) {
  .idx { grid-template-columns: 1fr; }
  .verdict { flex-direction: column; gap: 12px; }
  .card.tbl { padding: 4px 16px; }
  table, tbody, tr, td { display: block; width: 100%; }
  thead { display: none; }
  tr { padding: 14px 0; border-bottom: 1px solid var(--line); display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px 10px; }
  tr:last-child { border-bottom: 0; }
  td { border: 0; padding: 0; text-align: left !important; white-space: normal; }
  td.rank { display: none; }
  td.name { grid-column: 1 / -1; }
  td.vol, td.plan { grid-column: span 2; }
  td.earn { grid-column: 1 / -1; }
  .mob-only { display: inline; }
  .tbl-scroll { overflow: visible; }
  .info .tip { left: 0; right: auto; }
  td.act { grid-column: 1 / -1; padding: 4px 0 0; }
  .view { display: block; text-align: center; padding: 8px; }
  .name .co { max-width: none; }
  td[data-l]::before { content: attr(data-l); display: block; font-size: 11px; color: var(--muted); }
  td.c { text-align: left; }
}
$noise_css
</style>
</head>
<body>
<main>
<header class="top">
  <div>
  <h1>今日动量股</h1>
  <p>按 Qullamaggie 方法筛选 · 数据截至美股 $data_date 收盘 · 生成于 $generated</p>
  <p class="hdr-links"><a class="journal-btn" href="plan.html" target="_blank" rel="noopener">🤖 交易计划 ↗</a>
  <a class="journal-btn" href="market.html" target="_blank" rel="noopener">📊 美股市场 ↗</a>
  <a class="journal-btn" href="lynch.html" target="_blank" rel="noopener">🏛 林奇基本面 ↗</a>
  <a class="journal-btn" href="cross.html" target="_blank" rel="noopener">🔀 交叉股票 ↗</a>
  <a class="journal-btn" href="journal.html" target="_blank" rel="noopener">📒 个人复盘表 ↗</a></p>
  </div>
  <div class="clock" id="clock">
    <div class="clock-label" id="clock-label">距美股开盘</div>
    <div class="flip" id="flip" aria-hidden="true"></div>
    <div class="clock-sub" id="clock-sub"></div>
  </div>
</header>
<nav class="toc" aria-label="页面目录"><a href="#g-market">1 大盘环境</a><a href="#g-today">2 今日操作</a><a href="#g-long">3 长期视角</a><a href="#g-rates">4 利率与宏观</a></nav>
$alert_banner

<div class="grp-title" id="g-market"><span class="gn">1</span><div><h2>大盘环境 · 今天能不能做</h2><span class="small">晴雨表、大盘状态、情绪温度计、市场广度：先看环境，再看个股</span></div></div>
$barometer

<h2>大盘状态</h2>
<div class="card verdict s-$state">
  <div class="badge">$state_icon $state_label</div>
  <div>
    <p>$advice</p>
    <p class="why">$why</p>
  </div>
</div>
<div class="idx">$index_cards</div>
<p class="breadth">市场宽度：成交活跃的 $liquid 只股票里，$breadth50% 收在 50 日线上方（一般 &gt;60% 算健康，&lt;40% 偏弱）。</p>
<div class="gauges">$gauges</div>

<div class="mac-head"><h2>市场广度 · 宏观资金</h2><span class="small">鼠标移到小走势线上看每天的数值</span></div>
<div class="gauges">$macro</div>

<div class="grp-title" id="g-today"><span class="gn">2</span><div><h2>今日操作 · 做什么、怎么做</h2><span class="small">今天的 10 只候选，买卖规则，以及哪些日子要多等一等</span></div></div>

<div class="sec-head">
  <h2>今日关注 10 只</h2>
  <div class="tip-wrap">
    <button type="button" class="tip-btn" aria-describedby="rules">ⓘ 规则说明</button>
    <div class="tip" id="rules" role="tooltip">
      <h3>选股规则 · 程序自动筛</h3>
      <ol>
        <li><b>流动性</b>：股价 ≥ $$$min_price，20 日平均成交额 ≥ $$$min_dvol 万</li>
        <li><b>动量龙头</b>：1 / 3 / 6 个月涨幅任一项排进全市场前 $top_pct%（Q 说前 1–2%）</li>
        <li><b>波动够大</b>：ADR（20 日平均日内振幅）≥ $min_adr%，Q 偏好 &gt;5%，振幅小的票涨不动</li>
        <li><b>趋势向上</b>：收盘 &gt; 20 日线 &gt; 50 日线，50 日线上行，价格贴着 10 日线</li>
        <li><b>靠近高点</b>：距 63 日最高价不超过 $max_dist%，离 10 日线不超过 1.5 个 ADR（还没涨飞）</li>
        <li><b>排序</b>：动量 35% · 振幅收窄 25% · 靠近高点 15% · 量缩 15% · ADR 10%</li>
      </ol>
      <h3>交易规则 · 自己执行</h3>
      <ul>
        <li><b>看大盘</b>：纳指在上行的 10/20 日线之上才积极做，红灯只看不买</li>
        <li><b>看形态</b>：大涨后横盘 2–8 周，低点抬高、振幅越来越窄。程序只是初筛，不像就划掉</li>
        <li><b>入场</b>：突破开盘区间高点（1 / 5 / 60 分钟）时买</li>
        <li><b>止损</b>：设在当天最低点，止损距离超过 1 个 ADR 的不做</li>
        <li><b>仓位</b>：每笔最多亏账户的 0.5–1%（前 30 笔实盘不超过 0.5%）。仓位 = 账户 × 风险% ÷（买入价 − 止损价）</li>
        <li><b>卖出</b>：涨 3–5 天卖掉 1/3–1/2，止损移到成本；剩下的收盘跌破 10 日线（快票）或 20 日线就走</li>
        <li><b>财报</b>：财报前不开新仓</li>
      </ul>
      <p class="tip-foot">胜率通常只有 25–30%，靠亏小赚大：亏的控制在 1 个 ADR，赚的拿到 5–20 倍风险。</p>
    </div>
  </div>
</div>
<div class="card tbl tbl-scroll">
<table>
<thead><tr>
  <th>#</th><th>名称 / 代码</th><th>收盘</th><th>今日</th><th>1 个月</th><th>3 个月</th><th class="c">RS_SPY $rs_tip</th><th class="c">RS_QQQ</th><th>成交量</th>
  <th class="bk">收盘位置 $cp_tip</th><th class="bk">量比 $vr_tip</th><th class="bk">缺口 $gap_tip</th>
  <th class="bk">离 10/20 日线 $dma_tip</th><th class="bk">突破后 $bo_tip</th>
  <th>ADR $adr_tip</th>
  <th title="突破近 5 日高点买入；止损取近 5 日低点和“买点 − 1 个 ADR”中较近的">买点 / 止损</th>
  <th>下次财报 $earn_tip</th>
  <th class="c">10日</th><th class="c">20日</th><th class="c">50日</th><th></th>
</tr></thead>
<tbody>$rows</tbody>
</table>
</div>
<p class="note">成交量为最近一个交易日。蓝色表头的 5 列（收盘位置、量比、缺口、离 10/20 日线、突破后）用来判断真假突破：绿 = 符合真突破，橙 = 还要观察，红 = 像假突破；每列点 i 看算法和标准，完整判断步骤见 <a href="breakout.html" target="_blank" rel="noopener">🔍 真假突破怎么判断 ↗</a>。程序只算日线，盘中 VWAP、开盘 30 分钟量还要自己在图上看。公司名下面的小标签（鼠标移上去看说明）：Weinstein 阶段（只做第 2 阶段）、小市值（&lt; 20 亿美元，增发风险）、生物医药（一夜跳空风险）、单日 +X%（近一个月有单日暴涨，“彩票型”）、上涨平滑 / 跳跃式上涨、同行业几只走强、EPS / 营收不及预期、做空比例高、内部人净买入、次新股。ADR ≥ 5% 加粗（Q 的偏好）。买点 = 突破近 5 日高点，止损不超过 1 个 ADR，只是草稿，实盘按当天开盘区间和最低点调整。✓ = 收盘在该均线之上。点“查看”或公司名打开 TradingView 图表。
从 $scanned 只美股中，先选 1/3/6 个月涨幅前 3% 的龙头，再挑贴着均线、振幅收窄、靠近高点的 $setups 只，按评分取前 10。</p>
$fund

<div class="sec-head">
  <h2>交易铁律</h2>
  <div class="rule1 $rule1_color"><span class="badge">今天：$rule1_verdict</span></div>
</div>
<div class="card iron">
<ol>
  <li><b>看大盘，定生死与仓位</b>：这是总开关。纳指（QQQ）和标普（SPY）的 10 日、20 日均线<b>多头向上</b>时才积极出手；大盘均线走坏时，技术图形再漂亮也忍住不动。
    QQQ <b>跌破 20 日和 50 日均线</b>就空仓休息，老老实实练图，绝不用真钱硬做。
    <span class="now $rule1_color">今天：$rule1_why</span></li>
  <li><b>看动量，选谁能暴涨</b>：只买全市场过去 1–6 个月涨得最猛（前 1–2%）、有强势拉升 + 均线附近缩量横盘的领涨龙头，彻底放弃涨得慢的股票。</li>
  <li><b>设止损，截断亏损、让利润奔跑</b>：买入瞬间把止损挂在当天最低点，每笔最大亏损死守总资金的 <b>0.5–1%</b>；买对、脱离成本区后，用 10 日和 20 日均线拿住大波段，绝不赚点小钱就跑。
    <span class="sub">注意流动性：熊市里流动性枯竭，几千、几万欧元还能按屏幕价瞬间成交；资金到百万级，体量根本无法按预定止损价一下卖完，滑点亏损会放大很多倍。</span></li>
  <li><b>熊市和牛市</b>：真正的高手不是永远不亏钱，而是牛市敢赚 100 分，熊市控制自己最多吐回 30 分。</li>
</ol>
</div>

<details class="card manual" id="manual">
<summary><b>实操手册</b><span class="flow">大盘走多 → 强股缩量横盘 → 突破开盘前 5 分钟高点买入 → 跌破当天低点止损 · 点开看买入 / 仓位 / 卖出 / 复盘</span>
<button type="button" class="detail-btn" id="sell-open" aria-haspopup="dialog" aria-controls="sell-dialog">详细说明：怎么卖 ↗</button></summary>
<div class="manual-body">
  <div>
    <h3>一、买前 30 秒必查 4 步（全打勾才能买）</h3>
    <ol>
      <li><b>看大盘（天时对不对）</b>：打开 QQQ 日线图，确认 10 日均线在 20 日均线上方，且大盘整体往上走。大盘在跌或均线往下压，直接关掉软件休息。
        <span class="now $m1_color">今天：$m1_text</span></li>
      <li><b>挑牛股（是不是最强的）</b>：只找过去 1–3 个月暴涨过 30% 以上、日均振幅 ADR 大于 4–5% 的领涨龙头；未来 5 天内没有财报（TradingView 图表底部没有 E 图标，或看上面表里的“下次财报”）。</li>
      <li><b>等休息（形态紧不紧）</b>：暴涨完之后，股价在 10 日或 20 日均线上方横盘休息 2 周左右，每天涨跌幅越来越小、成交量越来越低，像被压紧的弹簧。</li>
      <li><b>抓突破（开盘冲不冲）</b>：美股开盘（荷兰时间一般 15:30，美欧夏令时错开的几周是 14:30，以右上角倒计时为准）后，等前 5 分钟走完，记下这 5 分钟的最高价（买点）和当天最低价（止损点）。
        股价放量冲破前 5 分钟最高价、同时突破日线横盘箱体上沿，立刻买入。上面表里的“买点”就是日线箱体上沿（近 5 日高点）。</li>
    </ol>
  </div>
  <div>
    <h3>二、算仓位与止损（买进瞬间必须做）</h3>
    <ul>
      <li>买入股数 = <span class="formula">总本金 × 0.5% ÷（买入价 − 当天最低价）</span>，仓位最多不超过总本金的 25%。</li>
      <li><b>挂死止损单</b>：买进后一秒都不要犹豫，立刻把自动止损单挂在进场当天最低价下方 0.3–0.5% 的冷门价（见 <a href="stops.html" target="_blank" rel="noopener">止损页</a>）。跌破就由系统自动砍仓，单笔最多只亏本金的 0.5%。</li>
      <li><b>算上成本</b>（按盈透、本金 €5,000 ≈ $$5,800、每笔风险 0.5% ≈ $$29 算）：来回佣金 + 换汇 + 价差不超过风险金额的 10%（约 $$3）。
        <ul>
          <li><b>佣金选 Pro 的 Tiered</b>：$$0.0035/股，每单最低 $$0.35，加上交易所和监管费约 <b>$$0.40/单</b>。一笔交易 = 买入 + 分两次卖 = 3 单 ≈ $$1.2，约占风险的 4%。Fixed 每单最低 $$1，3 单 $$3 ≈ 10%，不划算。</li>
          <li><b>换汇只做一次</b>：在 TWS 手动下 EUR.USD 外汇单，费用 0.002%、每笔最低 $$2，把钱换成美元放着。不用自动换汇（汇率上加 0.03%），更不要用每笔都换汇的券商（DEGIRO 每次 0.25%，买卖各一次）。</li>
          <li><b>实时行情约 $$10/月</b>（佣金够多可免，以账户管理页显示为准）。每月做 4 笔左右时，一年总成本约 $$180 ≈ 本金 3%：<b>先赚 3% 才回本</b>，所以少做、只做好形态。</li>
          <li><b>滑点通常比佣金贵</b>：突破时成交价常比挂单高 0.1–0.3%，$$700 的仓位来回约 $$1.5–4。入场用 stop-limit（触发价 + 限价上限），不用市价单。</li>
        </ul></li>
      <li><b>PDT 规则已取消</b>：2026-06-04 起，美国取消了“模式日内交易者”和 $$25,000 门槛（FINRA 26-10，券商可分阶段执行到 2027-10）。荷兰客户开在盈透爱尔兰（IBIE），执行时间没查到：账户里还显示日内交易次数的话，以券商为准。仍然<b>用现金账户、不加杠杆</b>；注意 T+1 结算，卖出的钱第二天才交割，别用没交割的钱买了又当天卖。详见 <a href="reliability.html" target="_blank" rel="noopener">参数可靠度分级</a>。</li>
    </ul>
    <div class="calc" id="calc">
      <div class="row">
        <div><label for="c-cap">总本金</label><input id="c-cap" type="number" inputmode="decimal" min="0" step="100" placeholder="10000"></div>
        <div><label for="c-risk">每笔风险 %</label><input id="c-risk" type="number" inputmode="decimal" min="0.1" max="2" step="0.1" value="0.5"></div>
        <div><label for="c-entry">买入价</label><input id="c-entry" type="number" inputmode="decimal" min="0" step="0.01" placeholder="5 分钟高点"></div>
        <div><label for="c-stop">止损价</label><input id="c-stop" type="number" inputmode="decimal" min="0" step="0.01" placeholder="当天最低价"></div>
      </div>
      <div class="out" id="c-out" aria-live="polite">填上四个数，自动算出能买多少股。本金和股价用同一种货币。</div>
    </div>
  </div>
  <div>
    <h3>三、卖法（四步走）</h3>
    <ol>
      <li><b>买错认赔（进场当天 ~ 第 2 天）</b>：只要股价跌破买入那一天的最低价（LOD），一秒钟都不要犹豫，立刻全部止损卖出，把亏损锁在总本金的 0.5% 以内，绝不让小亏变大亏。</li>
      <li><b>落袋锁定底线（第 3–5 个交易日）</b>：顺利上涨到第 3–5 个交易日，先卖出 1/3 到 1/2 锁定基础利润，同时立刻把剩余仓位的自动止损单上移到买入成本价。哪怕明天黑天鹅暴跌，最坏也是保本。</li>
      <li><b>拿住主升浪（第 5 天之后 ~ 数周）</b>：剩下的仓位不设固定止盈价，涨了 50%、100% 也不猜顶。每天收盘前（荷兰时间约 21:50–22:00）看日线：超强妖股收盘守在 10 日均线上方就死拿，正常领涨股守在 20 日均线上方就死拿。</li>
      <li><b>趋势结束清仓</b>：某天收盘正式跌破 10 日或 20 日均线（盘中短暂跌破先忍住，看收盘前最后 10 分钟是否真的收在均线下方），在收盘前最后几分钟或次日开盘全部清仓。</li>
    </ol>
    <p class="small" style="margin:6px 0 0;font-size:12.5px;color:var(--muted)">完整版（含财报避险、特殊交易日）点上面的“详细说明：怎么卖”。</p>
  </div>
  <div>
    <h3>四、复盘：交易日志（把学费变成经验）</h3>
    <ul>
      <li>每天收盘后把当天的买卖点截图保存，周末集中复盘。</li>
      <li>这笔止损是因为“形态本身没走好（自己手痒乱买）”，还是“标准形态但大盘突然跳水（正常试错成本）”？</li>
      <li>那笔卖飞的大牛股，是因为情绪紧张提前卖了，还是严格按跌破 20 日均线卖的？</li>
      <li><b>只有被复盘过的亏损才叫“学费”，不复盘的亏损只是“交智商税”。</b></li>
      <li>每做完 20 笔，看一次 <a href="journal.html" target="_blank" rel="noopener">个人复盘表 ↗</a> 的胜率、盈亏比和最大单笔亏损。</li>
    </ul>
  </div>
</div>
</details>

$noise_rule

<div class="grp-title" id="g-long"><span class="gn">3</span><div><h2>长期视角 · 底仓与深跌预警</h2><span class="small">几年维度的稳健持仓，和大盘是否进入深度回调</span></div></div>

<h2 id="core">稳健底仓 $core_n 只 · 长期持有</h2>
<div class="card tbl tbl-scroll">
<table>
<thead><tr>
  <th>#</th><th>名称 / 代码</th><th>收盘</th><th>市盈率 PE $pe_tip</th><th>股息率 $div_tip</th>
  <th>10日线</th><th>20日线</th><th>50日线</th><th>200日线 $ma200_tip</th><th></th>
</tr></thead>
<tbody>$core_rows</tbody>
</table>
</div>
<p class="note">均线列：上面是股价相对该均线的位置（+ 在上方 / − 在下方），下面是均线价格。整行标红 = 股价跌破 200 日线。
纳指 ETF 一次买 100 家公司，是最省心的底仓；其余是大而稳的龙头示例。ETF 的 PE 是成分股加权平均。名单在 longterm.py 顶部，可以按自己的理解改。底仓看的是几年，不用每天盯；跌破 200 日线不等于要卖，但值得去看看公司是不是出了问题。</p>

<h2 id="deep">大盘深跌预警</h2>
<div class="card deep-sum $deep_color">
  <div class="badge">整体股市：$deep_level</div>
  <div>
    <p>$deep_advice</p>
    <p class="why">$deep_summary</p>
  </div>
</div>
<div class="card tbl tbl-scroll" style="margin-top:12px">
<table>
<thead><tr>
  <th>#</th><th>指数 / 代码</th><th>收盘</th><th>距一年高点 $dd_tip</th>
  <th>10日线</th><th>20日线</th><th>50日线</th><th>200日线 $ma200_tip</th><th>状态</th>
</tr></thead>
<tbody>$index_rows</tbody>
</table>
</div>
<p class="note legend">预警条件：<b>跌破 200 日线</b>，或<b>从一年最高收盘价回撤 ≥ 15%</b>，任一满足即标红，第二天早上同时弹通知。
回撤分级：&lt;5% 正常波动 · 5–10% 小幅回调 · 10–15% 修正（“大跌 10%”）· 15–20% 深度回调 · ≥20% 熊市。整体状态以标普 500 为准。
ETF 是跟踪该指数、可以直接买的基金；荷兰券商（DEGIRO 等）买美国 ETF 受限，一般买欧洲上市的对应品种（如 CSPX、EQQQ）。</p>

<div class="grp-title" id="g-rates"><span class="gn">4</span><div><h2>利率与宏观 · 央行在做什么</h2><span class="small">美联储、欧洲央行的议息日程，以及利率变化对大盘的影响</span></div></div>

<div class="sec-head" id="cb">
  <h2>美欧央行议息日程 · 荷兰时间</h2>
  $cb_more_btn
</div>
<p class="cb-now">现在：美联储 <b>$fed_now</b> · 欧洲央行存款利率 <b>$ecb_now</b>　$cb_err</p>
<div class="card tbl tbl-scroll cb-wrap" id="cb-wrap">
<table>
<thead><tr>
  <th>央行</th><th>消息日期（荷兰时间）</th><th>会议计划日期</th><th>基准利率 $rate_tip</th><th>变化</th><th>备注</th>
</tr></thead>
<tbody>$cb_rows</tbody>
</table>
</div>
<p class="note">倒序排列，默认显示最近 $cb_shown 条（含接下来两次会议），点右上角“更多”看全部历史。每次运行自动补上新结果，累计保存在 data/rate_decisions.json。
“消息日期”是决议公布时间，已换算成荷兰时间（美国和欧洲切换夏令时的日子不同，个别几周会差一小时，已自动处理）。2025 年以前只记录有利率变动的会议，日期按生效日推算。
欧洲央行决议一般在公布后的下周三生效，所以公布后约一周这里才显示新利率。</p>

<div class="sec-head" id="impact">
  <h2>利率调整对大盘的影响</h2>
  <div class="tip-wrap">
    <button type="button" class="tip-btn" aria-describedby="imp-rules">ⓘ 怎么判断</button>
    <div class="tip" id="imp-rules" role="tooltip">
      <h3>看两件事</h3>
      <ul>
        <li><b>利率方向</b>：美联储最近半年是在降息、加息，还是没动（美股主要看美联储）</li>
        <li><b>大盘状态</b>：SPY / QQQ 在 10、20、50 日线上方还是下方，标普 / 纳指离一年高点跌了多少、是否跌破 200 日线</li>
      </ul>
      <h3>几种情形</h3>
      <ul>
        <li><b>利好降息</b>：大盘在 50 日线上方、跌幅 &lt;10% 时降息，是预防式“加油”（1995、2019、2024）</li>
        <li><b>救火降息</b>：大盘已跌破均线 / 跌超 10%，或一次降 50bp 以上、临时开会降息，说明在应对危机（2001、2008、2020）。降息后股市往往还会再跌</li>
        <li><b>加息压制、股市降温</b>：加息 + 大盘走弱，成长股最受压（2022）</li>
        <li><b>加息但股市扛得住</b>：加息 + 大盘仍强，经济偏热，要防转弱</li>
        <li><b>利率稳定</b>：半年没调息，涨跌主要看盈利和估值</li>
      </ul>
      <p class="tip-foot">这是按规则自动归类，帮助理解大环境，不是预测。利率只是影响股市的因素之一。</p>
    </div>
  </div>
</div>
<div class="card deep-sum $imp_color">
  <div class="badge">$imp_label</div>
  <div>
    <p>$imp_explain</p>
    <p class="why">$imp_basis</p>
    <p class="why">$imp_next</p>
  </div>
</div>
<div class="two">
  <div class="card">
    <h3>大盘均线 · QQQ / SPY</h3>
    $imp_ma
    <p class="note">✓ = 收盘在该均线上方，↑↓ = 均线本身的方向（和前一天比）。</p>
  </div>
  <div class="card">
    <h3>利息调整汇总</h3>
    $imp_changes
  </div>
</div>

<dialog class="sell" id="sell-dialog" aria-labelledby="sell-title">
<div class="sell-head"><h2 id="sell-title">卖出与止盈：四步傻瓜式出场规则</h2>
<button type="button" class="sell-close" id="sell-close" aria-label="关闭">✕</button></div>
<div class="sell-body">
<p class="lead">在 Qullamaggie 的交易体系里，买入只是入场券，卖出才真正决定你能赚多少钱。下面把他的卖出与止盈逻辑压缩成四步，严格按顺序执行即可。</p>

<h3>一、四步极简卖出与止盈规则</h3>
<div class="sell-step st1">
  <h4>第一步：买错认赔<span class="when">进场当天 ~ 第 2 天</span></h4>
  <ul>
    <li><b>触发条件</b>：只要股价跌破你买入那一天的最低价（LOD），一秒钟都不要犹豫，立刻全部止损卖出。</li>
    <li><b>目的</b>：把每一笔看错的亏损死死锁在总本金的 0.5% 以内，绝不让小亏变成大亏。</li>
  </ul>
</div>
<div class="sell-step st2">
  <h4>第二步：落袋锁定底线<span class="when">买入后第 3 ~ 5 个交易日</span></h4>
  <ul>
    <li><b>触发条件</b>：买进后股价顺利往上涨，走到了第 3 到第 5 个交易日。</li>
    <li><b>动作</b>：先卖出 1/3 到 1/2 的仓位锁定基础利润；同时立刻把剩余仓位的自动止损单上移到你的“买入成本价”。</li>
    <li><b>目的</b>：哪怕明天大盘突发黑天鹅暴跌，这笔交易最坏结果也是“白忙活（保本）”，心理压力彻底清零。</li>
  </ul>
</div>
<div class="sell-step st3">
  <h4>第三步：拿住主升浪<span class="when">第 5 天之后 ~ 数周</span></h4>
  <ul>
    <li><b>触发条件</b>：剩下的底仓不设任何固定止盈价格（哪怕已经涨了 50% 或 100% 也不猜顶）。</li>
    <li><b>动作</b>：每天美股收盘前（荷兰时间 21:50–22:00；美欧夏令时错开的几周是 20:50–21:00，半日市更早，以右上角倒计时为准）扫一眼日线图：
      <ul>
        <li>冲锋极猛的超强妖股：只要收盘价守在 <b>10 日均线</b>（绿线）上方就死拿；</li>
        <li>正常稳健的领涨股：只要收盘价守在 <b>20 日均线</b>（红线）上方就死拿。</li>
      </ul></li>
  </ul>
</div>
<div class="sell-step st4">
  <h4>第四步：趋势结束清仓<span class="when">最终离场信号</span></h4>
  <ul>
    <li><b>触发条件</b>：某天股价收盘正式跌破 10 日或 20 日均线。盘中短暂跌破先忍住，看美股收盘前最后 10 分钟是否真的收在均线下方。</li>
    <li><b>动作</b>：在收盘前最后几分钟（或次日开盘）将剩余底仓全部清仓，完成整笔波段交易。</li>
  </ul>
</div>

<h3>二、唯一的例外：遇到“财报日”提前避险</h3>
<div class="sell-step ex">
  <ul>
    <li>如果你拿着某只波段牛股一路沿着 20 日均线大赚，突然发现它明天就要发季度财报（图表底部出现 E 图标，或看上面表里的“下次财报”）：</li>
    <li>账面浮盈还不够厚（比如只赚了 10–15%）：建议在财报前<b>全部或大部分平仓</b>；</li>
    <li>已经大赚 40% 以上：<b>至少减仓一半</b>，用利润去扛隔夜跳空风险。</li>
  </ul>
</div>

<h3>三、特殊交易日：多看少动</h3>
<div class="sell-step sp">
  <ul>
    <li><b>半天交易日</b>：圣诞节前夕、感恩节次日（如 2026 年 11 月 27 日）、独立日前夕等，美股 13:00（纽约时间）就收盘，成交量异常清淡。</li>
    <li><b>四巫日</b>：每季度（3、6、9、12 月）第三个周五，股指期货、股指期权、个股期货、个股期权集中到期，常出现无规律的剧烈扫盘。</li>
    <li>这些日子里尽量<b>少开新突破单，多看少动</b>：清淡的成交量让突破很容易是假突破，剧烈扫盘又容易把止损扫掉。</li>
  </ul>
  <div class="sp-next">$special_days</div>
</div>
</div>
</dialog>

<footer>
  <p class="foot-links"><a href="https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/cup-with-handle" target="_blank" rel="noopener">📐 图形学学习 ↗</a>
  <a href="anti-ai.html" target="_blank" rel="noopener">🛡 防止被 AI 洗盘 ↗</a>
  <a href="breakout.html" target="_blank" rel="noopener">🔍 真假突破怎么判断 ↗</a>
  <a href="boxes.html" target="_blank" rel="noopener">📦 达瓦斯箱体 · 真假箱体 · 威科夫 Spring 图解 ↗</a>
  <a href="theories.html" target="_blank" rel="noopener">📈 道氏 · 波浪 · 杯柄 · VCP · 四阶段 · 五合一图解 ↗</a>
  <a href="reliability.html" target="_blank" rel="noopener">⚖️ 参数可靠度分级 ↗</a>
  <a href="signals.html" target="_blank" rel="noopener">🕯 看盘信号 ↗</a>
  <a href="filter5.html" target="_blank" rel="noopener">⏱ 5 秒快速过滤劣质突破 ↗</a>
  <a href="winrate.html" target="_blank" rel="noopener">🎯 提高 Kullamägi 方法的成功率 ↗</a>
  <a href="video-jack.html" target="_blank" rel="noopener">🎬 Jack Corsellis 教学视频 ↗</a>
  <a href="video-martin.html" target="_blank" rel="noopener">🏆 Martin Luk 的经验总结 ↗</a>
  <a href="stops.html" target="_blank" rel="noopener">🧷 止损单如何过滤机器人扫盘 ↗</a>
  <a href="pitfalls.html" target="_blank" rel="noopener">⚠️ Qullamaggie 交易法则注意事项 ↗</a>
  <a href="valuation.html" target="_blank" rel="noopener">🌡 参考指标 ↗</a>
  <a href="canslim.html" target="_blank" rel="noopener">📘 O'Neil CAN SLIM 笔记 ↗</a></p>
  仅供学习，不构成投资建议。数据来自 Yahoo Finance，可能有延迟或缺失。</footer>
</main>
<script>
// ---- 美股开盘倒计时（纽约时间 9:30 开 / 16:00 收，跳过周末和休市日）----
(function () {
  var HOLIDAYS = $holidays;   // NYSE 休市日
  var EARLY = $early;         // 半日市：当天 13:00 收盘
  var NY = "America/New_York";
  var nyFmt = new Intl.DateTimeFormat("en-US", { timeZone: NY, hourCycle: "h23",
    year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" });
  var localFmt = new Intl.DateTimeFormat("zh-CN", { weekday: "short", month: "numeric", day: "numeric",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
  function nyParts(t) {
    var o = {};
    nyFmt.formatToParts(new Date(t)).forEach(function (p) { o[p.type] = +p.value; });
    return o;
  }
  function offset(t) { var p = nyParts(t); return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second) - Math.floor(t / 1000) * 1000; }
  function nyToUtc(y, m, d, hh, mm) {          // 纽约墙上时间 → 时间戳（自动处理夏令时）
    var wall = Date.UTC(y, m - 1, d, hh, mm), t = wall - offset(wall);
    var o2 = offset(t); if (wall - o2 !== t) t = wall - o2;
    return t;
  }
  function sessions(now) {                      // 从今天起最近的交易时段
    var p = nyParts(now), out = [];
    for (var i = 0; i < 15 && out.length < 2; i++) {
      var day = new Date(Date.UTC(p.year, p.month - 1, p.day + i));
      var key = day.toISOString().slice(0, 10), wd = day.getUTCDay();
      if (wd === 0 || wd === 6 || HOLIDAYS.indexOf(key) >= 0) continue;
      var y = day.getUTCFullYear(), m = day.getUTCMonth() + 1, d = day.getUTCDate();
      out.push({ open: nyToUtc(y, m, d, 9, 30), close: nyToUtc(y, m, d, EARLY[key] ? 13 : 16, 0), early: !!EARLY[key] });
    }
    return out;
  }
  var flip = document.getElementById("flip"), label = document.getElementById("clock-label"),
      sub = document.getElementById("clock-sub"), clock = document.getElementById("clock");
  var lastKey = "", tiles = [];
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function draw(ms) {
    var s = Math.max(0, Math.floor(ms / 1000));
    var days = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60), sec = s % 60;
    var txt = (days ? days + "天" : "") + pad(h) + ":" + pad(m) + ":" + pad(sec);
    var key = txt.replace(/[0-9]/g, "0");
    if (key !== lastKey) {                      // 位数变了才重建格子
      flip.innerHTML = ""; tiles = [];
      txt.split("").forEach(function (ch) {
        var el = document.createElement("span");
        el.className = /[0-9]/.test(ch) ? "d" : (ch === ":" ? "sep" : "unit");
        el.textContent = ch; flip.appendChild(el); tiles.push(el);
      });
      lastKey = key; return;
    }
    txt.split("").forEach(function (ch, i) {
      var el = tiles[i];
      if (el.textContent !== ch) {
        el.textContent = ch;
        if (el.className.indexOf("d") === 0) { el.classList.remove("tick"); void el.offsetWidth; el.classList.add("tick"); }
      }
    });
  }
  function tick() {
    var now = Date.now(), ss = sessions(now);
    if (!ss.length) { sub.textContent = "休市日数据需要更新"; return; }
    var cur = ss[0], next = cur;
    if (now >= cur.close) next = ss[1] || cur;
    if (now >= cur.open && now < cur.close) {
      clock.classList.add("open");
      label.textContent = "美股交易中 · 距收盘";
      draw(cur.close - now);
      sub.textContent = "收盘 " + localFmt.format(cur.close) + "（本地时间）" + (cur.early ? " · 今天半日市" : "");
    } else {
      clock.classList.remove("open");
      label.textContent = "距美股开盘";
      draw(next.open - now);
      sub.textContent = "开盘 " + localFmt.format(next.open) + "（本地时间）" + (next.early ? " · 当天半日市，提前收盘" : "");
    }
  }
  tick(); setInterval(tick, 1000);
})();

// 仓位计算器：股数 = 本金 × 风险% ÷ (买入价 − 止损价)，仓位不超过本金 25%
(function () {
  var $$ = function (id) { return document.getElementById(id); };
  var cap = $$("c-cap"), risk = $$("c-risk"), entry = $$("c-entry"), stop = $$("c-stop"), out = $$("c-out");
  if (!cap) return;
  try { var saved = localStorage.getItem("calc-cap"); if (saved) cap.value = saved; } catch (e) {}
  function fmt(n, d) { return n.toLocaleString("zh-CN", { minimumFractionDigits: d, maximumFractionDigits: d }); }
  function calc() {
    try { localStorage.setItem("calc-cap", cap.value); } catch (e) {}
    var C = parseFloat(cap.value), R = parseFloat(risk.value) / 100, E = parseFloat(entry.value), S = parseFloat(stop.value);
    if (!(C > 0 && R > 0 && E > 0 && S > 0)) { out.textContent = "填上四个数，自动算出能买多少股。本金和股价用同一种货币。"; return; }
    if (S >= E) { out.innerHTML = '<span class="neg">止损价必须低于买入价。</span>'; return; }
    var per = E - S, byRisk = Math.floor(C * R / per), byCap = Math.floor(C * 0.25 / E), n = Math.min(byRisk, byCap);
    if (n < 1) { out.innerHTML = '<span class="neg">本金太小或止损太宽，连 1 股都买不了。</span>'; return; }
    var loss = n * per, pos = n * E, dist = per / E * 100;
    out.innerHTML = "买 <b>" + n + "</b> 股，约 " + fmt(pos, 0) + "（占本金 " + fmt(pos / C * 100, 1) + "%）。" +
      "止损距离 " + fmt(dist, 1) + "%，打到止损最多亏 " + fmt(loss, 0) + "（" + fmt(loss / C * 100, 2) + "%）。" +
      (byCap < byRisk ? '<br><span class="amber">已按“仓位不超过本金 25%”封顶。</span>' : "") +
      (dist > 8 ? '<br><span class="amber">止损超过 8%，通常大于 1 个 ADR，形态可能不够紧。</span>' : "");
  }
  [cap, risk, entry, stop].forEach(function (el) { el.addEventListener("input", calc); });
  calc();
})();

// 小走势线：鼠标 / 手指移动时显示当天数值
document.querySelectorAll(".spark").forEach(function (el) {
  var s = JSON.parse(el.getAttribute("data-s")), dot = el.querySelector(".dot"), cap = el.nextElementSibling;
  function at(clientX) {
    var r = el.getBoundingClientRect(), n = s.v.length;
    var i = Math.max(0, Math.min(n - 1, Math.round((clientX - r.left) / r.width * (n - 1))));
    dot.style.display = "block";
    dot.style.left = (i / (n - 1) * 100) + "%";
    dot.style.top = ((1 - (s.v[i] - s.lo) / (s.hi - s.lo)) * 100) + "%";
    cap.textContent = s.d[i] + " · " + s.v[i].toFixed(s.k) + s.u;
  }
  el.addEventListener("pointermove", function (e) { at(e.clientX); });
  el.addEventListener("pointerdown", function (e) { at(e.clientX); });
  el.addEventListener("pointerleave", function () { dot.style.display = "none"; cap.textContent = cap.getAttribute("data-def"); });
});

// 卖出规则弹框：按钮在 summary 里，点它只开弹框不展开手册
(function () {
  var dlg = document.getElementById("sell-dialog"), open = document.getElementById("sell-open"),
      close = document.getElementById("sell-close");
  if (!dlg || !open) return;
  open.addEventListener("click", function (e) {
    e.preventDefault(); e.stopPropagation();
    if (dlg.showModal) dlg.showModal(); else dlg.setAttribute("open", "");
  });
  close.addEventListener("click", function () { dlg.close(); });
  dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); });  // 点弹框外面关闭
})();

// 央行日程：更多 / 收起
(function () {
  var btn = document.getElementById("cb-more"), wrap = document.getElementById("cb-wrap");
  if (!btn || !wrap) return;
  var label = btn.textContent;
  btn.addEventListener("click", function () {
    var all = wrap.classList.toggle("all");
    btn.textContent = all ? "收起 ↑" : label;
    btn.setAttribute("aria-expanded", all ? "true" : "false");
  });
})();

// 手机上点按钮开关说明框，点别处关闭
document.addEventListener("click", function (e) {
  var btn = e.target.closest(".tip-btn, .info-btn");
  var mine = btn ? btn.closest(".tip-wrap") : null;
  var inTip = e.target.closest(".tip");
  document.querySelectorAll(".tip-wrap.open").forEach(function (w) {
    if (w !== mine && !(inTip && w.contains(inTip))) w.classList.remove("open");
  });
  if (mine) mine.classList.toggle("open");
});
</script>
</body>
</html>
""")


ADR_TIP = (
    '<span class="tip-wrap info"><button type="button" class="info-btn" aria-label="ADR 是什么">i</button>'
    '<span class="tip tip-sm" role="tooltip">'
    '<b>ADR = Average Daily Range，平均日内振幅</b>'
    '<span class="tl">过去 20 个交易日，每天（最高价 ÷ 最低价 − 1）的平均值。'
    '比如 6.6% 表示这只股票平均每天从最低到最高波动 6.6%。</span>'
    '<span class="tl"><b>选股</b>：Q 要求 &gt;5%（表里加粗的），&lt;4% 的票一般涨不动。</span>'
    '<span class="tl"><b>止损</b>：买点到止损不超过 1 个 ADR。例：ADR 6%、买在 $44，止损最低放在约 $41.4。</span>'
    '<span class="tl"><b>仓位</b>：ADR 越大，止损越宽，同样的风险下买的股数要越少。</span>'
    '</span></span>'
)


EARN_TIP = (
    '<span class="tip-wrap info"><button type="button" class="info-btn" aria-label="财报日说明">i</button>'
    '<span class="tip tip-sm" role="tooltip">'
    '<b>下次财报日</b>'
    '<span class="tl">公司已公布的写确切日期；还没公布的按上次财报 + 约 91 天预估，标“预估”。'
    '公司一般在财报前 2–4 周公布日期，公布后这里会自动更新。</span>'
    '<span class="tl"><b>Q 的规则</b>：财报前不开新仓。财报会让股价跳空 ±20%，止损来不及生效。</span>'
    '<span class="tl"><b>红色</b> = 14 天内有财报，这只先别买，等财报后再看（可能变成 EP 机会）。</span>'
    '</span></span>'
)
EARN_SOON_DAYS = 14


def _tip(label: str, body: str) -> str:
    return (f'<span class="tip-wrap info"><button type="button" class="info-btn" aria-label="{label}">i</button>'
            f'<span class="tip tip-sm" role="tooltip">{body}</span></span>')


PE_TIP = _tip("市盈率说明", (
    '<b>PE = 市盈率 = 股价 ÷ 每股盈利</b>'
    '<span class="tl">用过去 12 个月的盈利算。PE 20 表示按现在的利润，要 20 年才能“赚回”股价。下面小字是按分析师预期的明年盈利算的“预期 PE”。</span>'
    '<span class="tl"><b>多少算高/低</b>（大致）：'
    '&lt;15 偏低 · 15–25 正常 · 25–40 偏高 · &gt;40 很高。标普 500 长期平均约 16–17，近几年在 20–25。</span>'
    '<span class="tl"><b>注意</b>：高增长公司（科技）PE 常年 30+，低增长公司（银行、日用品）常年 10–20。'
    '最好和同行业、和它自己过去 5 年比，而不是只看绝对数。PE 偏低也可能是市场觉得它要走下坡路。</span>'))

RS_TIP = _tip("RS 相对强度说明", (
    '<b>RS = 相对强度 = 个股收盘价 ÷ SPY（或 QQQ）收盘价</b>'
    '<span class="tl">缩略图是最近 3 个月（63 个交易日）的 RS 线，虚线是起点。线往上走 = 跑赢大盘，往下走 = 跑输大盘。'
    '下面的数字是近 20 个交易日（约 1 个月）RS 的变化。</span>'
    '<span class="tl"><b style="color:var(--up)">绿 走强</b>：近 20 日 RS 上升（跑赢大盘）<br>'
    '<b style="color:var(--amber)">橙 走弱</b>：近 20 日 RS 下跌，但不到 10%<br>'
    '<b style="color:var(--down)">红 特别弱</b>：近 20 日 RS 跌超过 10%，或创 3 个月新低</span>'
    '<span class="tl"><b>🚩 小红旗</b>：只属于纳指 100 的股票，旗插在 RS_QQQ 格；只属于标普 500 的，插在 RS_SPY 格；'
    '两个指数都有的、两个都不属于的，不插旗。Qullamaggie 的领涨股应该明显跑赢大盘：两格都绿最好。</span>'))

DIV_TIP = _tip("股息率说明", (
    '<b>股息率 = 每年每股分红 ÷ 股价</b>'
    '<span class="tl">比如股价 $100、每年分红 $3，股息率 3%：买 €10,000 每年大约分到 €300（税前）。下面小字是每股年股息。</span>'
    '<span class="tl"><b>多少算高/低</b>：&lt;1% 低 · 1–3% 中等 · 3–6% 高 · &gt;6% 很高。标普 500 平均约 1.2–1.5%。</span>'
    '<span class="tl"><b>注意</b>：股息率很高常常是因为股价暴跌（“股息陷阱”），之后可能砍分红。'
    '成长公司（谷歌、伯克希尔）分得少或不分，把钱拿去扩张或回购，不代表不好。</span>'
    '<span class="tl">荷兰居民拿美股分红，美国预扣 15%，可在荷兰报税时抵扣。</span>'))

MA200_TIP = _tip("200 日线说明", (
    '<b>200 日均线 = 过去 200 个交易日（约 10 个月）的平均收盘价</b>'
    '<span class="tl">最常用的“长期趋势线”。股价在上方 = 长期上升趋势；跌破 = 趋势转弱，很多基金会减仓。</span>'
    '<span class="tl">10 / 20 日线看短期（几周），50 日线看中期（两三个月），200 日线看长期。</span>'
    '<span class="tl">“刚跌破 / 刚站上”指最近 5 个交易日内发生；小字里的“向上 / 向下”是 200 日线本身和一个月前相比的方向。</span>'))

DD_TIP = _tip("回撤说明", (
    '<b>距一年高点 = 当前收盘 ÷ 过去 252 个交易日最高收盘价 − 1</b>'
    '<span class="tl">也叫“回撤”。−12% 表示比一年里的最高点低了 12%。下面小字是高点日期。</span>'
    '<span class="tl"><b>分级</b>：&lt;5% 正常波动 · 5–10% 小幅回调 · 10–15% 修正 · 15–20% 深度回调 · ≥20% 熊市。</span>'
    '<span class="tl">参考：标普 500 平均每年会有一次 10% 左右的回调，20% 以上的熊市大约每 5–6 年一次。</span>'))


CP_TIP = _tip("收盘位置说明", (
    '<b>收盘位置 =（收盘 − 当天最低）÷（当天最高 − 当天最低）</b>'
    '<span class="tl">100% = 收在当天最高点，0% = 收在最低点。下面小字是当天最高 / 最低价。</span>'
    '<span class="tl"><b style="color:var(--up)">绿 ≥67%</b>：收在上 1/3，买盘撑到收盘，真突破的样子<br>'
    '<b style="color:var(--amber)">橙 33–67%</b>：中间，不算强<br>'
    '<b style="color:var(--down)">红 &lt;33%</b>：收在下 1/3，长上影线，冲高被卖回来，假突破的典型</span>'
    '<span class="tl">突破当天最要紧；还在横盘的日子参考即可。</span>'))

VR_TIP = _tip("量比说明", (
    '<b>量比 = 最近一个交易日成交量 ÷ 之前 20 个交易日的平均成交量</b>'
    '<span class="tl">不含当天，所以和“成交量”列的绝对数配合看。</span>'
    '<span class="tl"><b style="color:var(--up)">绿 ≥2×</b>：放量，突破当天要的就是这个（EP 要 3× 以上）<br>'
    '<b style="color:var(--amber)">橙 1.5–2×</b>：有放量，但不够<br>'
    '<span class="chk m">灰 &lt;1×</span>：缩量</span>'
    '<span class="tl"><b>看场合</b>：突破当天量比 &lt;1.5× 是假突破信号；'
    '但还在箱体里横盘、或突破后回调时，<b>缩量反而是好事</b>（卖的人少）。放量下跌才是坏事。</span>'))

GAP_TIP = _tip("缺口说明", (
    '<b>缺口 = 近 20 个交易日里最近一次向上跳空</b>'
    '<span class="tl">条件：开盘价高于前一天最高价，且比前一天收盘高 ≥2%。下面小字是几天前跳的、跳了多少。</span>'
    '<span class="tl"><b style="color:var(--up)">未回补</b>：之后的最低价一直没跌进前一天的价格区间，强势，常是突破缺口 / EP<br>'
    '<b style="color:var(--amber)">部分回补</b>：跌进了前一天最高价以下，但没碰到前一天收盘价<br>'
    '<b style="color:var(--down)">已回补</b>：跌到了前一天收盘价，缺口被吃掉，1–3 天内回补多半是假突破</span>'
    '<span class="tl"><b>—</b> = 近 20 天没有这样的跳空，不影响判断。</span>'))

DMA_TIP = _tip("离均线说明", (
    '<b>离 10 日线 = 收盘 ÷ 10 日均线 − 1</b>（大字），小字是离 20 日线。'
    '<span class="tl"><b style="color:var(--up)">绿</b>：在 10 日线上方 1 个 ADR 以内，贴着均线，买点风险小<br>'
    '<b style="color:var(--amber)">橙</b>：在 10 日线上方超过 1 个 ADR，离得远了，追进去止损要放很宽<br>'
    '<b style="color:var(--down)">红</b>：跌破 10 日线</span>'
    '<span class="tl">突破后缩量回踩 10/20 日线不破，是加仓 / 重新买回的位置；'
    '收盘跌破 10 日线（快票）或 20 日线，是 Q 的卖出信号。</span>'))

BO_TIP = _tip("突破后说明", (
    '<b>突破 = 收盘高于“之前 20 个交易日的最高价”（箱顶）</b>'
    '<span class="tl">程序找最近 60 天里最近一次从箱体里收上去的那天，数它之后每天收盘是不是还在箱顶之上。小字是箱顶价格和突破日。</span>'
    '<span class="tl"><b style="color:var(--up)">站上 N 天（N ≥4）</b>：过了 1–3 天验证期，突破成立<br>'
    '<b style="color:var(--amber)">站上 1–3 天</b>：验证中，这几天跌回箱体就是假突破<br>'
    '<b style="color:var(--amber)">重新站上</b>：中间跌回过，又收回来了（洗盘后收复）<br>'
    '<b style="color:var(--down)">跌回箱体</b>：现在收盘在箱顶下面，突破失败；3 天站不回去就别再碰<br>'
    '<span class="chk m">未突破</span>：60 天内没有突破，还在箱体里，小字是要突破的箱顶</span>'
    '<span class="tl">表里的“买点”用的是近 5 日高点，比这里的 20 日箱顶低，所以可能“未突破”但已接近买点。</span>'))


def _chk(cls: str, main: str, sub: str, label: str, tip: str) -> str:
    return (f'<td data-l="{label}"><span class="chk {cls}">{main}</span><span class="sub">{sub}</span>'
            f'<span class="mob-only"> {tip}</span></td>')


def _breakout_cells(r) -> str:
    """真假突破 5 列。旧缓存没有这些字段时显示 —。"""
    g = lambda k: getattr(r, k, None)  # noqa: E731
    if g("bo_state") is None or pd.isna(g("bo_state")):
        return "".join(f'<td data-l="{lb}">—</td>' for lb in ("收盘位置", "量比", "缺口", "离 10/20 日线", "突破后"))
    cp = r.close_pos
    cp_cls = "g" if cp >= 2 / 3 else ("a" if cp >= 1 / 3 else "r")
    rng = "上 1/3" if cp >= 2 / 3 else ("中间" if cp >= 1 / 3 else "下 1/3")
    out = _chk(cp_cls, f"{cp * 100:.0f}%", rng, "收盘位置", CP_TIP)

    vr = round(float(r.vol_r20), 1)  # 按显示的一位小数分级，免得 0.98 显示成 1.0× 却标缩量
    vr_cls, vr_sub = (("g", "放量") if vr >= 2 else ("a", "略放量") if vr >= 1.5
                      else ("", "正常") if vr >= 1 else ("m", "缩量"))
    out += _chk(vr_cls, f"{vr:.1f}×", vr_sub, "量比", VR_TIP)

    if r.gap_state == "none":
        out += _chk("m", "—", "近 20 天无跳空", "缺口", GAP_TIP)
    else:
        lab, cls = {"open": ("未回补", "g"), "partial": ("部分回补", "a"), "filled": ("已回补", "r")}[r.gap_state]
        ago = "今天" if r.gap_ago == 0 else f"{r.gap_ago:.0f} 天前"
        out += _chk(cls, lab, f"{ago} · 跳空 +{r.gap_pct * 100:.1f}%", "缺口", GAP_TIP)

    d10, d20 = r.d10, r.d20
    d_cls = "r" if d10 < 0 else ("a" if d10 * 100 > r.adr else "g")
    out += _chk(d_cls, f"{d10 * 100:+.1f}%", f"20 日线 {d20 * 100:+.1f}%", "离 10/20 日线", DMA_TIP)

    st, days, lvl = r.bo_state, r.bo_days, r.bo_level
    when = "" if pd.isna(r.bo_ago) else ("今天突破" if r.bo_ago == 0 else f"{r.bo_ago:.0f} 天前突破")
    if st == "held":
        main, cls = f"站上 {days:.0f} 天", ("g" if days >= 4 else "a")
    elif st == "reclaim":
        main, cls = f"重新站上 {days:.0f} 天", "a"
    elif st == "failed":
        main, cls = "跌回箱体", "r"
    else:
        main, cls = "未突破", "m"
    sub = f"箱顶 {lvl:.2f}" + (f" · {when}" if when else "")
    out += _chk(cls, main, sub, "突破后", BO_TIP)
    return out


def _ma_cell(r: dict, n: int, digits: int = 2) -> str:
    vs, val = r[f"vs{n}"], r[f"sma{n}"]
    extra = ""
    if n == 200:
        if r["cross200"]:
            extra = f'<span class="flag {"down" if r["cross200"] == "刚跌破" else "up"}">{r["cross200"]}</span>'
        elif r["below200"]:
            extra = '<span class="flag down">已跌破</span>'
        val_txt = f'{val:,.{digits}f} · {"向上" if r["up200"] else "向下"}'
    else:
        val_txt = f"{val:,.{digits}f}"
    return (f'<td data-l="{n}日线">{_pct(vs, 1)}<span class="sub">{val_txt}</span>{extra}</td>')


def _core_row(i: int, r: dict, tv_layout: str) -> str:
    tv_sym = r["sym"].replace("-", ".")
    url = html.escape(f"https://www.tradingview.com/chart/{tv_layout + '/' if tv_layout else ''}"
                      f"?symbol={r['exch']}%3A{tv_sym}&interval=D")
    if r["pe"]:
        pe = (f'<span class="lvl {r["pe_color"]}">{r["pe"]:.1f}</span> <span class="{r["pe_color"]}">{r["pe_label"]}</span>'
              + (f'<span class="sub">预期 {r["fpe"]:.1f}</span>' if r["fpe"] else "")
              + (f'<span class="sub">资料日期 {r["info_date"][5:]}</span>' if r.get("info_date") else ""))
    else:
        pe = f'<span class="sub">{r["pe_label"]}</span>'
    if r["div_yield"] > 0:
        dy = (f'<span class="lvl {r["div_color"]}">{r["div_yield"] * 100:.2f}%</span> <span class="{r["div_color"]}">{r["div_label"]}</span>'
              f'<span class="sub">每股 ${r["div_rate"]:.2f}/年</span>')
    else:
        dy = '<span class="sub">不分红</span>'
    return (
        f'<tr class="{"warn-row" if r["below200"] else ""}"><td class="rank">{i}</td>'
        f'<td class="name"><a href="{url}" target="_blank" rel="noopener">{html.escape(r["cn"])}</a>'
        f'<span class="tk">{r["sym"]}</span><span class="why-line">{html.escape(r["why"])}</span></td>'
        f'<td data-l="收盘">{r["close"]:,.2f}<span class="sub">{_pct(r["chg1d"], 1)}</span></td>'
        f'<td data-l="市盈率 PE">{pe}<span class="mob-only"> {PE_TIP}</span></td>'
        f'<td data-l="股息率">{dy}<span class="mob-only"> {DIV_TIP}</span></td>'
        + "".join(_ma_cell(r, n) for n in (10, 20, 50, 200))
        + f'<td class="act"><a class="view" href="{url}" target="_blank" rel="noopener">查看 ↗</a></td></tr>'
    )


def _index_row(i: int, r: dict, tv_layout: str) -> str:
    url = html.escape(f"https://www.tradingview.com/chart/{tv_layout + '/' if tv_layout else ''}"
                      f"?symbol={r['tv'].replace(':', '%3A')}&interval=D")
    status = ("".join(f'<span class="flag down">⚠ {html.escape(w)}</span><br>' for w in r["warn"])
              or f'<span class="flag {r["dd_color"]}">{r["dd_label"]}</span>')
    return (
        f'<tr class="{"warn-row" if r["warn"] else ""}"><td class="rank">{i}</td>'
        f'<td class="name"><a href="{url}" target="_blank" rel="noopener">{html.escape(r["cn"])}</a>'
        f'<span class="tk">{html.escape(r["sym"])}</span><span class="why-line">ETF：{html.escape(r["etf"])} · 数据 {r["date"]}</span></td>'
        f'<td data-l="收盘">{r["close"]:,.2f}<span class="sub">{_pct(r["chg1d"], 1)}</span></td>'
        f'<td data-l="距一年高点"><span class="lvl {r["dd_color"]}">{r["drawdown"] * 100:+.1f}%</span>'
        f'<span class="sub">高点 {r["high"]:,.0f} · {r["high_date"][5:]}</span><span class="mob-only"> {DD_TIP}</span></td>'
        + "".join(_ma_cell(r, n, 0) for n in (10, 20, 50, 200))
        + f'<td class="c" data-l="状态">{status}</td></tr>'
    )

# NYSE 休市日 / 半日市（每年底补下一年：nyse.com/markets/hours-calendars）
NYSE_HOLIDAYS = [
    "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19",
    "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25",
    "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18",
    "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24",
]
NYSE_EARLY_CLOSE = {"2026-11-27": 1, "2026-12-24": 1, "2027-11-26": 1}


def _rs_cells(d: dict | None, rs_mod) -> str:
    """RS_SPY、RS_QQQ 两格。只属于一个指数时，在那个指数的格子里插小红旗。"""
    if not d:
        return '<td class="rs" data-l="RS_SPY">—</td><td class="rs" data-l="RS_QQQ">—</td>'
    spx, ndx = d.get("in_spx"), d.get("in_ndx")
    return (rs_mod.cell(d.get("spy"), "SPY", bool(spx and not ndx))
            + rs_mod.cell(d.get("qqq"), "QQQ", bool(ndx and not spx)))


def _earn_cell(r) -> str:
    nxt = getattr(r, "earn_next", "")
    if not isinstance(nxt, str) or not nxt:
        return '<td class="earn" data-l="下次财报"><span class="sub">暂无数据</span></td>'
    d = date.fromisoformat(nxt)
    days = (d - date.today()).days
    est = bool(getattr(r, "earn_est", False))
    last = getattr(r, "earn_last", "")
    sub = f"{days} 天后" + (" · 预估" if est else "")
    if est and isinstance(last, str) and last:
        sub += f" · 上次 {last[5:]}"
    soon = days <= EARN_SOON_DAYS
    main = f"{'约 ' if est else ''}{nxt}" + (" ⚠" if soon else "")
    cls = ' class="earn-soon"' if soon else ""
    return (f'<td class="earn" data-l="下次财报"><span{cls}>{main}</span><span class="mob-only"> {EARN_TIP}</span>'
            f'<span class="sub">{sub}</span></td>')


def _ind(r) -> str:
    """名称下面的行业标记：点板块名打开美股市场页对应的 tab。"""
    lab = market.sector_label(r.symbol, str(getattr(r, "sector", "") or ""))
    if not lab["cn"] and not lab["industry"]:
        return ""
    tag = ""
    if lab["tags"]:
        tag = "".join(f'<a href="market.html#{k}" target="_blank" rel="noopener" '
                      f'title="在美股市场页查看{html.escape(cn)}板块">{html.escape(cn)} {k}</a>' for cn, k in lab["tags"])
    elif lab["cn"]:
        tag = f'<span>{html.escape(lab["cn"])}</span> · '
    return f'<span class="ind">{tag}{html.escape(lab["industry"])}</span>'


STAGE_TXT = {
    "1": ("第 1 阶段", "m", "筑底：30 周线走平，之前没有上涨。Weinstein 不在这个阶段买"),
    "2": ("第 2 阶段", "g", "上升：股价在向上的 30 周线之上，Weinstein 只在这个阶段买"),
    "2?": ("第 2 阶段？", "a", "股价在 30 周线之上，但均线还在往下：可能刚从第 1 阶段转入第 2 阶段，也可能是反弹"),
    "3": ("第 3 阶段", "a", "做头：之前涨过，30 周线开始走平。容易冲高回落"),
    "4": ("第 4 阶段", "r", "下跌：股价在向下的 30 周线之下，不碰"),
    "4?": ("第 4 阶段？", "r", "股价跌破 30 周线，均线还在向上：趋势可能在变坏"),
}


def _flags(r) -> str:
    """名称下面的提醒标签：Weinstein 阶段、小市值、生物医药、近期单日暴涨。"""
    out = []
    st = str(getattr(r, "stage", "") or "")
    if st in STAGE_TXT:
        lab, c, tip = STAGE_TXT[st]
        out.append(f'<span class="fl {c}" title="Weinstein 四阶段（150 日线≈30 周线）：{tip}">{lab}</span>')
    mcap = getattr(r, "mcap", None)
    small = mcap is not None and mcap == mcap and mcap < 2e9
    if small:
        out.append(f'<span class="fl a" title="市值 &lt; 20 亿美元：盘后宣布增发、第二天跌 20–40% 的情况常见。'
                   f'单只仓位降到 20% 以下，少拿过夜">小市值 ${mcap / 1e9:.2f}B</span>')
    ind = market.sector_label(r.symbol, str(getattr(r, "sector", "") or ""))["industry"]
    if any(k in ind for k in ("Biotech", "Drug Manufacturers", "Pharmaceutical")):
        out.append('<span class="fl a" title="生物医药：临床数据、FDA 结果、增发都会让股价一夜跳空 ±30% 以上，止损挡不住。仓位减半或不拿过夜">生物医药</span>')
    mx = getattr(r, "max1d", None)
    if mx is not None and mx == mx and mx >= 0.15:
        out.append(f'<span class="fl a" title="近 21 个交易日里有一天涨了 {mx * 100:.0f}%。学术研究（MAX 效应）：近期有单日暴涨的“彩票型”股票，之后平均回报偏差；'
                   f'EP 跳空除外，要看是不是有真催化剂">单日 +{mx * 100:.0f}%</span>')
    out += _flags2(r)
    return f'<span class="flags">{"".join(out)}</span>' if out else ""


def _g(r, k):
    """取一列数字，缺失返回 None。"""
    v = getattr(r, k, None)
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


def _ipo_years(r):
    d = str(getattr(r, "fv_ipo", "") or "")
    try:
        return (date.today() - date.fromisoformat(d)).days / 365.25
    except ValueError:
        return None


def _flags2(r) -> list[str]:
    """2026-12-20 新增：上涨平滑度、同行业走强数、财报不及预期、做空比例、内部人买入、次新股。"""
    out = []
    fip, up, dn = _g(r, "fip"), _g(r, "up_days"), _g(r, "dn_days")
    if fip is not None:
        tip = (f"过去半年 126 个交易日里，上涨日 {up * 100:.0f}%、下跌日 {dn * 100:.0f}%。"
               "研究（Da 等 2014，frog-in-the-pan）：同样涨幅，靠很多小阳线慢慢涨上去的，之后更能继续涨；靠少数几天跳空拉上去的，动量更容易消失")
        if fip <= -0.10:
            out.append(f'<span class="fl g" title="{tip}">上涨平滑</span>')
        elif fip >= 0:
            out.append(f'<span class="fl a" title="{tip}。这只上涨日不比下跌日多，涨幅主要来自少数几天">跳跃式上涨</span>')
    n = _g(r, "peers_ind")
    if n is not None:
        ind = html.escape(str(getattr(r, "fv_industry", "") or ""))
        lst = html.escape(str(getattr(r, "peers_list", "") or ""))
        lst = lst if lst and lst != "nan" else ""
        tip = (f"同一细分行业（{ind}）今天还有 {n:.0f} 只在龙头名单里（1/3/6 个月涨幅前 3%）{('：' + lst) if lst else ''}。"
               "整个行业一起走强，比单只孤军突破更可靠（行业动量）。生物科技、软件这类大行业本来股票就多，数字要打折看")
        if n >= 3:
            out.append(f'<span class="fl g" title="{tip}">同行业 {n:.0f} 只走强</span>')
        elif n == 0:
            out.append(f'<span class="fl m" title="{tip}。这只是行业里唯一的龙头：要么是个股催化剂，要么行业还没动起来">行业里只它强</span>')
        else:
            out.append(f'<span class="fl m" title="{tip}">同行业 {n:.0f} 只</span>')
    es, ss = _g(r, "fv_eps_surp"), _g(r, "fv_sales_surp")
    # 动量股大多财报超预期，所以只标例外：没超预期的（超了多少看明细表）
    if es is not None and es < 0:
        out.append(f'<span class="fl r" title="上次财报 EPS 比预期低 {-es * 100:.1f}%：涨势缺少业绩支撑，更依赖情绪。'
                   f'动量龙头大多财报超预期，没超的是少数">EPS 不及预期</span>')
    if ss is not None and ss < 0:
        out.append(f'<span class="fl a" title="上次财报营收比预期低 {-ss * 100:.1f}%。只有 EPS 超、营收没超的，财报后的漂移（PEAD）更弱、更短">营收不及预期</span>')
    sf = _g(r, "fv_short_float")
    if sf is not None and sf >= 0.20:
        out.append(f'<span class="fl a" title="做空占流通股 {sf * 100:.0f}%。研究发现做空比例高的股票平均之后跑输；'
                   f'逼空大涨只是少数，而且来去都快">做空 {sf * 100:.0f}%</span>')
    it = _g(r, "fv_insider_trans")
    if it is not None and it >= 0.01:
        out.append(f'<span class="fl g" title="近 6 个月内部人持股净增加 {it * 100:+.1f}%。内部人买入有信息含量（卖出多是个人原因，参考价值低）。'
                   f'去 Finviz 或 openinsider 看是不是公开市场真金白银买的，期权行权不算">内部人净买入</span>')
    y = _ipo_years(r)
    if y is not None and y < 3:
        out.append(f'<span class="fl m" title="上市 {y:.1f} 年。O\'Neil 喜欢新股第一次筑底后的突破；学术研究发现新股长期平均跑输。'
                   f'短线突破可以做，别当长期持有">次新股 {y:.1f} 年</span>')
    return out


def _fmt(v, kind, cls_fn=None):
    if v is None:
        return '<td class="mu">—</td>'
    cls = cls_fn(v) if cls_fn else ""
    if kind == "pct":
        t = f"{v * 100:+.1f}%" if abs(v) < 0.1 else f"{v * 100:+.0f}%"
    elif kind == "pct1":
        t = f"{v * 100:.1f}%"
    elif kind == "sh":
        t = f"{v / 1e9:.2f}B" if v >= 1e9 else f"{v / 1e6:.1f}M"
    else:
        t = f"{v:.2f}"
    return f'<td class="{cls}">{t}</td>'


def _fund_table(top: pd.DataFrame) -> str:
    """候选的基本面和筹码明细（Finviz）+ 上涨平滑度 + 同行业走强数。"""
    if "fv_short_float" not in top and "fip" not in top:
        return ""
    pn = lambda v: "pos" if v > 0 else ("neg" if v < 0 else "")  # noqa: E731
    g25 = lambda v: "pos" if v >= 0.25 else ("neg" if v < 0 else "")  # noqa: E731
    rows = []
    for r in top.itertuples():
        up, dn, fip = _g(r, "up_days"), _g(r, "dn_days"), _g(r, "fip")
        sm = "—" if up is None else f"{up * 100:.0f}% / {dn * 100:.0f}%"
        smc = "" if fip is None else ("pos" if fip <= -0.10 else ("wa" if fip >= 0 else ""))
        n = _g(r, "peers_ind")
        y = _ipo_years(r)
        ipo = str(getattr(r, "fv_ipo", "") or "")
        sr = _g(r, "fv_short_ratio")
        sf = _g(r, "fv_short_float")
        sf_t = "—" if sf is None else f"{sf * 100:.1f}%" + (f" / {sr:.1f} 天" if sr is not None else "")
        io, it = _g(r, "fv_insider_own"), _g(r, "fv_insider_trans")
        ins = "—" if io is None and it is None else (f"{io * 100:.1f}%" if io is not None else "—") + " / " + \
            (f"{it * 100:+.1f}%" if it is not None else "—")
        rows.append(
            f'<tr><td><b>{html.escape(r.symbol)}</b></td>'
            f'<td class="{smc}">{sm}</td>'
            f'<td class="{"pos" if n is not None and n >= 3 else ("mu" if n == 0 else "")}">{"—" if n is None else f"{n:.0f} 只"}</td>'
            f'{_fmt(_g(r, "fv_eps_qq"), "pct", g25)}{_fmt(_g(r, "fv_sales_qq"), "pct", g25)}'
            f'{_fmt(_g(r, "fv_eps_surp"), "pct", pn)}{_fmt(_g(r, "fv_sales_surp"), "pct", pn)}'
            f'{_fmt(_g(r, "fv_inst_trans"), "pct", pn)}'
            f'<td class="{"pos" if it is not None and it >= 0.01 else ""}">{ins}</td>'
            f'{_fmt(_g(r, "fv_shs_float"), "sh", lambda v: "wa" if v < 2e7 else "")}'
            f'<td class="{"wa" if sf is not None and sf >= 0.20 else ""}">{sf_t}</td>'
            f'{_fmt(_g(r, "fv_beta"), "num", lambda v: "wa" if v >= 2 else "")}'
            f'<td class="{"wa" if y is not None and y < 3 else "mu"}">{ipo[:7] if ipo and ipo != "nan" else "—"}</td></tr>')
    return f"""<details class="card fund"><summary>📋 候选的基本面和筹码明细（点开）</summary>
<div class="tbl-scroll"><table>
<thead><tr><th>代码</th>
<th title="过去半年 126 个交易日里上涨日 / 下跌日的占比。上涨日多 10 个百分点以上 = 平滑（绿）；上涨日不比下跌日多 = 跳跃（橙）">上涨日 / 下跌日</th>
<th title="同一细分行业今天还有几只在龙头名单里（1/3/6 个月涨幅前 3%）。≥ 3 绿；生物科技、软件这类大行业数字要打折看">同行业走强</th>
<th title="最近一个季度 EPS 比去年同季度。O'Neil 的 C：≥ 25%（绿）">EPS 同比</th>
<th title="最近一个季度营收比去年同季度。≥ 25% 绿">营收同比</th>
<th title="上次财报 EPS 比分析师预期高多少">EPS 超预期</th>
<th title="上次财报营收比分析师预期高多少。两样都超的，财报后漂移更持久">营收超预期</th>
<th title="最近一个季度机构持股变化（O'Neil 的 I：机构在增持）">机构持股变化</th>
<th title="内部人持股比例 / 近 6 个月内部人持股变化（正 = 净买入，≥ +1% 绿）">内部人 持股 / 变化</th>
<th title="可流通股数。&lt; 2000 万股为低流通盘（橙）：同样的资金推得更高，两个方向都更猛">流通股</th>
<th title="做空股数占流通股 / 按日均量算的回补天数。≥ 20% 橙">做空比例</th>
<th title="相对大盘的弹性。≥ 2 橙：大盘回调时跌得更多，大盘转弱时先减它">Beta</th>
<th title="上市年月。3 年内为次新股（橙）">上市</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div>
<p class="note">数据来自 Finviz 个股页（当天缓存）；上涨日占比和同行业走强数由程序用日线和龙头名单算。这些维度和动量、RS 不是同一类信息，用来补充判断，不进排序。
分析师上调预期（A 级）Finviz 没有历史，暂时没收录。每一项的可靠度见 <a href="reliability.html#others" target="_blank" rel="noopener">⚖️ 参数可靠度分级 · 第五节 ↗</a>。</p>
</details>"""


def _pct(x: float, digits: int = 0) -> str:
    cls = "pos" if x > 0 else ("neg" if x < 0 else "")
    return f'<span class="{cls}">{x * 100:+.{digits}f}%</span>'


def _vol(v: float) -> str:
    if v >= 1e9:
        return f"{v / 1e9:.2f}B"
    if v >= 1e6:
        return f"{v / 1e6:.2f}M"
    return f"{v / 1e3:.0f}K"


def _ma(flag: bool, label: str) -> str:
    return f'<td class="c" data-l="{label}"><span class="ma {"y" if flag else "n"}">{"✓" if flag else "✗"}</span></td>'


def _index_card(r: dict) -> str:
    chip = lambda ok, t: f'<span class="chip {"y" if ok else "n"}">{t} {"✓" if ok else "✗"}</span>'  # noqa: E731
    return (
        f'<div class="card"><div class="top"><span class="sym">{r["sym"]}</span>'
        f'<span class="nm">{html.escape(r["name"])}</span></div>'
        f'<div class="px">{r["close"]:.2f} <small>{_pct(r["chg1d"], 1)}</small></div>'
        f'<div class="chips">{chip(r["above10"], "10日")}{chip(r["above20"], "20日")}{chip(r["above50"], "50日")}'
        f'{chip(r["up10"], "10日线向上")}</div></div>'
    )


RATE_TIP = _tip("基准利率说明", (
    '<b>美联储</b>：联邦基金利率目标区间（银行间隔夜借钱的利率），比如 3.75–4.00%。'
    '<span class="tl"><b>欧洲央行</b>：存款便利利率 DFR（银行把钱存在央行拿的利息），是欧元区现在的主要政策利率。</span>'
    '<span class="tl"><b>bp</b> = 基点，1bp = 0.01%。+25bp = 加息 0.25%。</span>'
    '<span class="tl"><b>对股市</b>：降息让借钱便宜、债券吸引力下降，通常利好股市（尤其成长股）；加息相反。但要看降息的原因，见下面“利率调整对大盘的影响”。</span>'
    '<span class="tl">荷兰的房贷、储蓄利率跟着欧洲央行走。</span>'))


def _cb_rows(recs: list, rates_mod, shown: int) -> str:
    out = []
    today = date.today()
    first_up = {}
    for r in recs:
        if r["status"] == "upcoming":
            first_up[r["bank"]] = r["announce"]  # 倒序，最后写入的是最近的一次
    for i, r in enumerate(recs):
        cls = []
        if i >= shown:
            cls.append("more")
        if r["status"] == "upcoming" and first_up.get(r["bank"]) == r["announce"]:
            cls.append("next-row")
        when = rates_mod.nl_time(r["announce_nl"], r["kind"] != "history")
        sub = ""
        if r["kind"] == "history":
            sub = f"生效 {r.get('effective', '')}"
        elif r.get("press_nl"):
            sub = f"发布会 {r['press_nl'][11:16]}"
        bank_rate = rates_mod.fmt_rate(r["bank"], r.get("after") or r.get("before"))
        if r["status"] == "upcoming":
            rate = f'<span class="sub">现 {bank_rate}</span>' if r.get("before") else '<span class="sub">—</span>'
            days = (date.fromisoformat(r["announce"]) - today).days
            note = f'<span class="flag amber">还有 {days} 天</span>'
            chg = '<span class="sub">待开会</span>'
        elif r["status"] == "pending":
            rate = bank_rate
            chg = '<span class="sub">已公布，数据待更新</span>'
            note = ""
        else:
            rate = bank_rate
            c = r["change_bp"]
            if c > 0:
                chg = f'<span class="chg-up">加息 +{c}bp</span>'
            elif c < 0:
                chg = f'<span class="chg-down">降息 {c}bp</span>'
            else:
                chg = '<span class="sub">不变</span>'
            note = ""
        if r["kind"] == "unscheduled":
            note += '<span class="flag down">临时会议</span>'
        elif r["kind"] == "history":
            note += '<span class="sub">历史变动</span>'
        out.append(
            f'<tr class="{" ".join(cls)}">'
            f'<td class="name"><span class="bank">{rates_mod.BANK_CN[r["bank"]]}</span>'
            f'<span class="tk">{"FED" if r["bank"] == "FED" else "ECB"}</span></td>'
            f'<td data-l="消息日期（荷兰时间）">{when}<span class="sub">{sub}</span></td>'
            f'<td data-l="会议计划日期">{rates_mod.planned(r)}</td>'
            f'<td data-l="基准利率">{rate}</td>'
            f'<td data-l="变化">{chg}</td>'
            f'<td data-l="备注">{note}</td></tr>'
        )
    return "".join(out)


def _imp_ma(regime: dict) -> str:
    out = []
    for r in regime["rows"]:
        if r["sym"] not in ("QQQ", "SPY"):
            continue
        chips = "".join(
            f'<span class="chip {"y" if r[f"above{n}"] else "n"}">{n}日 {r[f"sma{n}"]:.2f} '
            f'{"✓" if r[f"above{n}"] else "✗"}{(" ↑" if r[f"up{n}"] else " ↓") if n in (10, 20) else ""}</span>'
            for n in (10, 20, 50))
        out.append(f'<div class="ma-line"><span class="sym">{r["sym"]}</span>'
                   f'<span class="px">{r["close"]:.2f}</span><span class="chips">{chips}</span></div>')
    return "".join(out)


def _imp_changes(imp: dict, rates_mod) -> str:
    out = []
    for bank, key, cyc in (("FED", "fed_changes", "fed_cycle"), ("ECB", "ecb_changes", "ecb_cycle")):
        items = "".join(
            f'<li><span>{r["announce"]}</span>'
            f'<span class="{"chg-up" if r["change_bp"] > 0 else "chg-down"}">'
            f'{"加息" if r["change_bp"] > 0 else "降息"} {r["change_bp"]:+d}bp</span>'
            f'<span>→ {rates_mod.fmt_rate(bank, r["after"])}</span></li>'
            for r in imp[key])
        out.append(f'<p class="cyc"><b>{rates_mod.BANK_CN[bank]}</b>：{html.escape(imp[cyc])}</p>'
                   f'<ul class="cuts">{items or "<li>暂无数据</li>"}</ul>')
    return "".join(out)


# 交易铁律（md 报告用；网页上的版本写在 PAGE 模板里）
IRON_RULES_TEXT = [
    ("看大盘，定生死与仓位", "总开关。QQQ 和 SPY 的 10 日、20 日均线多头向上时才积极出手；均线走坏时图形再漂亮也忍住。"
     "QQQ 跌破 20 日和 50 日均线就空仓休息，只练图，绝不用真钱硬做。"),
    ("看动量，选谁能暴涨", "只买全市场过去 1–6 个月涨得最猛（前 1–2%）、强势拉升后在均线附近缩量横盘的领涨龙头，彻底放弃涨得慢的股票。"),
    ("设止损，截断亏损、让利润奔跑", "买入瞬间把止损挂在当天最低点，每笔最大亏损死守总资金的 0.5–1%；买对、脱离成本区后用 10/20 日均线拿住大波段，"
     "绝不赚点小钱就跑。熊市流动性枯竭，资金越大越难按止损价成交，滑点会放大。"),
    ("熊市和牛市", "高手不是永远不亏钱，而是牛市敢赚 100 分，熊市最多吐回 30 分。"),
]

VIX_TIP = _tip("VIX 说明", (
    '<b>VIX = 芝加哥期权交易所恐慌指数</b>'
    '<span class="tl">用标普 500 期权价格算出的“市场预期未来 30 天波动有多大”，俗称恐慌温度计。</span>'
    '<span class="tl"><b>15 以下</b>：市场极度平静、乐观（牛市常态，不适合抄底）。</span>'
    '<span class="tl"><b>25–30</b>：市场进入明显紧张与下跌调整期。</span>'
    '<span class="tl"><b>35–40 以上（飙升尖峰）</b>：极度恐慌。历史上 VIX 冲破 35 甚至 40，说明散户和机构都在不计成本割肉逃命，'
    '往往对应大盘阶段性底部，是分批买入稳健底仓（标普 500 或优质蓝筹）的好机会。</span>'
    '<span class="tl">颜色：绿 &lt;20 不用管 · 黄 20–25 · 橙 25–35 · 红 ≥35 极度恐慌。</span>'))

FNG_TIP = _tip("恐惧与贪婪指数说明", (
    '<b>CNN Fear &amp; Greed Index（恐惧与贪婪指数）</b>'
    '<span class="tl">CNN 用 7 个指标（动量、新高新低、期权、垃圾债需求、避险需求等）合成的 0–100 分。</span>'
    '<span class="tl"><b>75 以上</b>：极度贪婪，风险高，绝不追高。</span>'
    '<span class="tl"><b>25 以下（Extreme Fear 极度恐惧）</b>：市场已经跌出恐慌情绪，稳健长线资金可以开始分批建仓。</span>'
    '<span class="tl">颜色：红 &lt;25 · 橙 25–45 · 绿 45–55 中性 · 黄 55–75 · 红 ≥75。两头都是极端，都要留意。</span>'))

SPX_TIP = _tip("标普 500 回调说明", (
    '<b>标普 500 距一年最高收盘价的跌幅</b>（SPY 跟踪这个指数），下面小字是相对 200 日均线的位置。'
    '<span class="tl">从最高点回调 <b>10%</b> 叫“技术性修正”；</span>'
    '<span class="tl">回调 <b>15–20%</b> 已经进入非常扎实的中长线黄金坑区域；</span>'
    '<span class="tl">遇到金融危机或大熊市跌超 <b>25–30%</b>，是几年一遇的超级大底。</span>'
    '<span class="tl">跌破 200 日均线 = 长期趋势转弱。动量交易按铁律空仓，底仓才考虑分批。</span>'))

NDX_TIP = _tip("纳指 100 回调说明", (
    '<b>纳斯达克 100 距一年最高收盘价的跌幅</b>（QQQ 跟踪这个指数），下面小字是相对 200 日均线的位置。'
    '<span class="tl">以科技股为主，弹性更大：正常回调 <b>15–20%</b> 很常见，回调 <b>25–30%</b> 属于深度恐慌区。</span>'
    '<span class="tl">颜色：绿 &lt;10% · 黄 10–15% · 橙 15–25% · 红 ≥25%。</span>'))


def _gauges(g: dict) -> str:
    def tile(name, tip, d, val, sub):
        if not d:
            return (f'<div class="gauge"><div class="g-top"><span>{name}</span>{tip}</div>'
                    f'<div class="g-val">—</div><div class="g-sub">暂无数据</div></div>')
        return (f'<div class="gauge {d["color"]}"><div class="g-top"><span>{name}</span>{tip}</div>'
                f'<div class="g-val">{val}</div><div class="g-lbl">{html.escape(d["label"])}</div>'
                f'<div class="g-sub">{sub}</div></div>')
    v, f, s, n = g.get("vix"), g.get("fng"), g.get("spx"), g.get("ndx")
    out = [
        tile("VIX 恐慌指数", VIX_TIP, v, f'{v["value"]:.2f}<small>{v["chg"]:+.2f}</small>' if v else "",
             f'数据 {v["date"]}' if v else ""),
        tile("恐惧与贪婪指数", FNG_TIP, f, f'{f["value"]:.0f}<small>/ 100</small>' if f else "",
             (f'昨天 {f["prev"]:.0f} · 一周前 {f["week"]:.0f} · 一月前 {f["month"]:.0f}'
              if f and f.get("prev") is not None and f.get("week") is not None and f.get("month") is not None else "")),
    ]
    for name, tip, d in (("标普 500 距高点", SPX_TIP, s), ("纳指 100 距高点", NDX_TIP, n)):
        sub = ""
        if d:
            sub = (f'<span class="neg">跌破 200 日线（{d["vs200"] * 100:+.1f}%）</span>' if d["below200"]
                   else f'在 200 日线上方（{d["vs200"] * 100:+.1f}%）')
        out.append(tile(name, tip, d, f'{d["value"] * 100:+.1f}%' if d else "", sub))
    return "".join(out)


def _stage_tip(s: dict) -> str:
    return _tip(f"{s['name']}说明", (
        f"<b>{s['icon']} {s['name']}（{s['tag']}）</b>"
        f'<span class="tl"><b>均线</b>：{s["ma"]}</span>'
        f'<span class="tl"><b>VIX</b>：{s["vix"]}</span>'
        f'<span class="tl"><b>占长期时间</b>：{s["share_txt"]}；<b>单次持续</b>：{s["dur"]}（{s["dur_note"]}）</span>'
        f'<span class="tl"><b>历史样本</b>：{s["samples"]}</span>'
        f'<span class="tl"><b>动量仓</b>：{s["momentum"]}</span>'
        f'<span class="tl"><b>稳健底仓</b>：{s["core"]}</span>'))


def _barometer(cl: dict | None) -> str:
    if not cl:
        return '<section class="card baro"><div class="baro-head"><h2>行情晴雨表</h2></div><p class="note">指数数据暂缺。</p></section>'
    cur = cl["stage"]
    segs = []
    for s in climate.STAGES:
        on = s["id"] == cur
        segs.append(
            f'<div class="seg s{s["id"]}{" cur" if on else ""}" style="flex-grow:{s["share"]}">'
            + ('<span class="seg-cur">当前</span>' if on else "")
            + f'<div class="seg-top"><span class="seg-ic" aria-hidden="true">{s["icon"]}</span>{_stage_tip(s)}</div>'
            f'<div class="seg-name">{s["id"]}. {s["name"]}</div><div class="seg-tag">{s["tag"]}</div>'
            f'<div class="seg-dur">单次 {s["dur"]}</div><div class="seg-share">占长期时间 {s["share_txt"]}</div></div>')
    info = cl["info"]
    why = "".join(f'<span class="ck {"y" if c["ok"] else "n"}">{"✓" if c["ok"] else "✗"} {html.escape(c["text"])}</span>'
                  for c in cl["checks"][cur])
    gaps = []
    for s in climate.STAGES:
        if s["id"] in (cur, 2):
            continue
        miss = [c["text"] for c in cl["checks"][s["id"]] if not c["ok"]]
        if miss:
            gaps.append(f'<p class="gap">距 {s["icon"]} {s["name"]}还差：{html.escape("；".join(miss))}</p>')
    return (
        f'<section class="card baro s{cur}">'
        f'<div class="baro-head"><h2>行情晴雨表</h2>'
        f'<div class="baro-now">当前：<b>{info["icon"]} {info["name"]}</b><span class="baro-tag">{info["tag"]}</span></div></div>'
        f'<div class="baro-bar">{"".join(segs)}</div>'
        f'<p class="baro-axis">色块宽度大致按长期时间占比画（历史粗略统计），鼠标移到 ⓘ 看每个阶段的特征、历史样本和操作指令。阶段由程序每天按均线和 VIX 自动判断。</p>'
        f'<div class="baro-why"><b>判断依据</b>　{why}{"".join(gaps)}</div>'
        f'<div class="baro-action"><h3>当前阶段操作建议</h3><ul>'
        f'<li><b>动量仓</b>：{html.escape(info["momentum"])}</li>'
        f'<li><b>稳健底仓</b>：{html.escape(info["core"])}</li></ul></div>'
        f'</section>')


def special_days(n: int = 4, horizon: int = 200) -> list[tuple[date, str]]:
    """接下来的半日市和四巫日（3/6/9/12 月第三个周五，遇休市提前到周四）。"""
    today = date.today()
    out = [(date.fromisoformat(d), "半日市") for d in NYSE_EARLY_CLOSE]
    for y in (today.year, today.year + 1):
        for m in (3, 6, 9, 12):
            d = date(y, m, 15)                         # 第三个周五在 15–21 号之间
            d += timedelta(days=(4 - d.weekday()) % 7)
            if str(d) in NYSE_HOLIDAYS:
                d -= timedelta(days=1)
            out.append((d, "四巫日"))
    out = sorted(x for x in out if 0 <= (x[0] - today).days <= horizon)
    return out[:n]


def _noise_html() -> str:
    try:
        return noise.section(NYSE_HOLIDAYS, NYSE_EARLY_CLOSE)
    except Exception as e:  # noqa: BLE001
        return f'<section class="card nz"><h2>美股量价两步防骗法则</h2><p class="note">生成失败：{html.escape(str(e))}</p></section>'


def _special_html() -> str:
    days = special_days()
    if not days:
        return ""
    wd = "一二三四五六日"
    items = "".join(
        f"<span>{d:%m-%d} 周{wd[d.weekday()]} · {label}"
        f"{' · 今天' if d == date.today() else ''}</span>" for d, label in days)
    return f'<b style="font-size:12.5px">接下来：</b>{items}'


MMFI_TIP = _tip("MMFI 说明", (
    '<b>MMFI = 股价在 50 日均线上方的美股占比</b>'
    '<span class="tl">市场广度：看“全市场到底有多少股票在真涨”。</span>'
    '<span class="tl">从 <b>20% 以下</b>回升并突破 <b>50%</b>：大多数股票都在转强，这时做突破成功率极高。</span>'
    '<span class="tl">指数在涨但 MMFI <b>跌破 40%</b>：只有少数巨头在撑场面，千万别重仓。</span>'
    '<span class="tl">本页数值由程序用每天扫描的约 5500 只美股自己算（不含 ETF、权证、优先股），和 TradingView 的 $MMFI 口径接近，个别点会有几个百分点差别。虚线是 20% 和 50%。</span>'))

MMTH_TIP = _tip("MMTH 说明", (
    '<b>MMTH = 股价在 200 日均线上方的美股占比</b>'
    '<span class="tl">市场广度：用来确认美股整体是处于长期健康牛市（通常在 <b>55–75% 以上</b>）还是大熊市。</span>'
    '<span class="tl">颜色：绿 ≥55% · 黄 40–55% · 橙 25–40% · 红 &lt;25%（熊市特征）。虚线是 55%。</span>'
    '<span class="tl">同样由程序自算，口径接近 $MMTH。</span>'))

US10Y_TIP = _tip("US10Y 说明", (
    '<b>US10Y = 美国 10 年期国债收益率</b>'
    '<span class="tl">判断宏观资金松紧，这是全球资产定价的“地心引力”。</span>'
    '<span class="tl">只要 US10Y 处于<b>平稳或缓慢下行</b>趋势，科技成长股就很容易走牛；一旦它像加息周期那样<b>大幅往上飙升</b>，高估值股票就会承压。</span>'
    '<span class="tl">颜色按最近 1 个月（20 个交易日）的变化：下跌或 ±15bp 内绿 · 上涨 15–40bp 橙 · 超过 40bp 红。1bp = 0.01%。</span>'))

DXY_TIP = _tip("DXY 说明", (
    '<b>DXY = 美元指数</b>（美元对欧元、日元、英镑等一篮子货币）'
    '<span class="tl">判断宏观资金松紧：美元暴涨通常会抽紧全球流动性，压制跨国科技巨头（如苹果、微软）的海外利润；美元走弱或横盘时，美股更容易走出顺畅牛市。</span>'
    '<span class="tl">颜色按最近 1 个月的涨跌：±1.5% 内或下跌绿 · 涨 1.5–3% 橙 · 涨超 3% 红。</span>'
    '<span class="tl">对荷兰的你：美元走强时，用欧元计的美股持仓会多一点汇兑收益，反之亦然。</span>'))


def _spark(d: dict, unit: str, digits: int, fixed: tuple | None = None) -> str:
    vals, dates = d.get("values") or [], d.get("dates") or []
    if len(vals) < 2:
        return ""
    guides = d.get("guides") or []
    lo, hi = fixed if fixed else (min(vals + guides), max(vals + guides))
    if hi == lo:
        hi = lo + 1
    pad = (hi - lo) * 0.08
    lo, hi = lo - pad, hi + pad
    W, H = 200, 40
    x = lambda i: i / (len(vals) - 1) * W  # noqa: E731
    y = lambda v: H - (v - lo) / (hi - lo) * H  # noqa: E731
    path = "M" + " L".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(vals))
    gl = "".join(f'<line class="gd" x1="0" x2="{W}" y1="{y(g):.1f}" y2="{y(g):.1f}" vector-effect="non-scaling-stroke"/>'
                 for g in guides)
    data = html.escape(json.dumps(dict(v=vals, d=dates, lo=lo, hi=hi, u=unit, k=digits)), quote=True)
    first = f"{dates[0]} → {dates[-1]}"
    return (f'<div class="spark" data-s="{data}" role="img" aria-label="近 {len(vals)} 个交易日走势，{first}">'
            f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" aria-hidden="true">{gl}'
            f'<path class="ln" d="{path}" vector-effect="non-scaling-stroke"/></svg><span class="dot"></span></div>'
            f'<div class="spark-cap" data-def="近 {len(vals)} 个交易日 · {first}">近 {len(vals)} 个交易日 · {first}</div>')


def _macro(g: dict) -> str:
    def tile(name, grp, tip, d, val, sub, spark):
        if not d:
            return (f'<div class="gauge"><div class="g-top"><span>{name} <span class="grp">· {grp}</span></span>{tip}</div>'
                    f'<div class="g-val">—</div><div class="g-sub">暂无数据（下次扫描后出现）</div></div>')
        return (f'<div class="gauge {d["color"]}"><div class="g-top"><span>{name} <span class="grp">· {grp}</span></span>{tip}</div>'
                f'<div class="g-val">{val}</div><div class="g-lbl">{html.escape(d["label"])}</div>'
                f'<div class="g-sub">{sub}</div>{spark}</div>')
    f, t, u, x = g.get("mmfi"), g.get("mmth"), g.get("us10y"), g.get("dxy")
    return "".join([
        tile("MMFI", "市场广度", MMFI_TIP, f,
             f'{f["value"]:.0f}%<small>{f["chg5"]:+.0f} 点 / 5 日</small>' if f else "",
             f'60 日最低 {f["low60"]:.0f}% · {f["n"]:,} 只股票' if f else "",
             _spark(f, "%", 1) if f else ""),
        tile("MMTH", "市场广度", MMTH_TIP, t,
             f'{t["value"]:.0f}%<small>{t["chg5"]:+.0f} 点 / 5 日</small>' if t else "",
             f'{t["n"]:,} 只股票（满 200 天数据的）' if t else "",
             _spark(t, "%", 1) if t else ""),
        tile("US10Y", "宏观资金", US10Y_TIP, u,
             f'{u["value"]:.2f}%<small>{u["chg20"]:+.0f}bp / 1 个月</small>' if u else "",
             f'50 日均值 {u["ma50"]:.2f}% · 数据 {u["date"]}' if u else "",
             _spark(u, "%", 2) if u else ""),
        tile("DXY", "宏观资金", DXY_TIP, x,
             f'{x["value"]:.1f}<small>{x["chg20"] * 100:+.1f}% / 1 个月</small>' if x else "",
             f'50 日均值 {x["ma50"]:.1f} · 数据 {x["date"]}' if x else "",
             _spark(x, "", 1) if x else ""),
    ])


def _manual_step1(regime: dict) -> dict:
    q = next((r for r in regime.get("rows", []) if r["sym"] == "QQQ"), None)
    if not q:
        return dict(m1_color="", m1_text="暂无数据")
    ok = q["sma10"] > q["sma20"] and q["up10"] and q["up20"]
    rel = "上方" if q["sma10"] > q["sma20"] else "下方"
    txt = (f"QQQ 10 日线 {q['sma10']:.2f} 在 20 日线 {q['sma20']:.2f} {rel}，"
           f"10 日线{'向上' if q['up10'] else '向下'}、20 日线{'向上' if q['up20'] else '向下'}。")
    txt += "✓ 可以往下查第 2–4 步。" if ok else "✗ 直接关掉软件休息。"
    return dict(m1_color="up" if ok else "down", m1_text=html.escape(txt))


CB_SHOWN = 10


def _rate_parts(recs, imp, regime, rates_mod, err) -> dict:
    if not recs or rates_mod is None or imp is None:
        empty = '<tr><td colspan="6">暂无数据</td></tr>'
        return dict(cb_more_btn="", fed_now="—", ecb_now="—", cb_err=html.escape(err or "利率数据获取失败"),
                    rate_tip=RATE_TIP, cb_rows=empty, cb_shown=CB_SHOWN, imp_color="", imp_label="暂无数据",
                    imp_explain="", imp_basis="", imp_next="", imp_ma=_imp_ma(regime), imp_changes="")
    rows = rates_mod.table_rows(recs)
    more = len(rows) - CB_SHOWN
    btn = (f'<button type="button" class="tip-btn" id="cb-more" aria-expanded="false" aria-controls="cb-wrap">'
           f'更多（{more} 条历史）↓</button>') if more > 0 else ""
    return dict(
        cb_more_btn=btn, fed_now=imp["fed_now"], ecb_now=imp["ecb_now"],
        cb_err=f'<span class="amber">{html.escape(err)}，以下用已保存的记录</span>' if err else "",
        rate_tip=RATE_TIP, cb_rows=_cb_rows(rows, rates_mod, CB_SHOWN), cb_shown=CB_SHOWN,
        imp_color=imp["color"], imp_label=html.escape(imp["label"]), imp_explain=html.escape(imp["explain"]),
        imp_basis=html.escape(imp["basis"]), imp_next=html.escape(imp["next"]),
        imp_ma=_imp_ma(regime), imp_changes=_imp_changes(imp, rates_mod),
    )


def build(top: pd.DataFrame, regime: dict, stats: dict, names: dict, states: dict, describe, generated: str,
          params: dict, core: list | None = None, idx: dict | None = None, tv_layout: str = "",
          rate_recs: list | None = None, imp: dict | None = None, rates_mod=None, rate_err: str = "",
          gauges: dict | None = None, macro_g: dict | None = None, rs_data: dict | None = None) -> str:
    import rs as rs_mod
    rs_data = rs_data or {}
    core = core or []
    idx = idx or dict(rows=[], warned=[], summary="指数数据缺失", advice="", color="", level="无数据")
    banner = ""
    if idx["warned"]:
        items = "；".join(f"{r['cn']} {'、'.join(r['warn'])}" for r in idx["warned"])
        banner = f'<div class="alert-banner">⚠ 大盘深跌预警：{html.escape(items)}。<a href="#deep">看详情 ↓</a></div>'
    mc = regime.get("mom_crash")
    if mc:
        banner += (f'<div class="alert-banner amber">⚠ 动量崩盘风险期：{mc["sym"]} 在 {mc["low_date"]} 从一年高点跌了 {-mc["dd"] * 100:.0f}%，'
                   f'之后已反弹 {mc["bounce"] * 100:.0f}%（{mc["days"]} 个交易日）。熊市见底后的头几个月，去年的龙头常常跑输、动量策略容易连亏：'
                   f'仓位减半，只做最强的。<a href="reliability.html#others" target="_blank" rel="noopener">为什么 ↗</a></div>')
    rows = []
    for i, r in enumerate(top.itertuples(), 1):
        nm = html.escape(names.get(r.symbol, ""))
        url = html.escape(getattr(r, "tv_url", "") or f"https://www.tradingview.com/chart/?symbol={r.symbol}")
        rows.append(
            f'<tr><td class="rank">{i}</td>'
            f'<td class="name"><a href="{url}" target="_blank" rel="noopener">{nm}</a>'
            f'<span class="tk">{r.symbol}</span>{_ind(r)}{_flags(r)}</td>'
            f'<td data-l="收盘">{r.close:.2f}</td>'
            f'<td data-l="今日">{_pct(r.chg1d, 1)}</td>'
            f'<td data-l="1 个月">{_pct(r.r1m)}</td>'
            f'<td data-l="3 个月">{_pct(r.r3m)}</td>'
            f'{_rs_cells(rs_data.get(r.symbol), rs_mod)}'
            f'<td class="vol" data-l="成交量">{_vol(r.vol_today)}<span class="sub">均量 {_vol(r.avg_vol)}</span></td>'
            f'{_breakout_cells(r)}'
            f'<td class="adr" data-l="ADR"><span class="{"adr-hi" if r.adr >= 5 else ""}">{r.adr:.1f}%</span>'
            f'<span class="mob-only"> {ADR_TIP}</span></td>'
            f'<td class="plan" data-l="买点 / 止损">&gt; {r.entry:.2f}<span class="sub">止损 {r.stop:.2f}（−{r.risk_pct:.1f}%）</span></td>'
            f'{_earn_cell(r)}'
            f'{_ma(r.close > r.sma10, "10日线")}{_ma(r.close > r.sma20, "20日线")}{_ma(r.close > r.sma50, "50日线")}'
            f'<td class="act"><a class="view" href="{url}" target="_blank" rel="noopener" '
            f'title="在 TradingView 打开 {r.symbol} 图表">查看 ↗</a></td></tr>'
        )
    st = states[regime["overall"]]
    q = next(r for r in regime["rows"] if r["sym"] == "QQQ")
    iwm = next((r for r in regime["rows"] if r["sym"] == "IWM"), None)
    why = "判断依据：" + describe(q)
    if iwm:
        why += " " + describe(iwm)
    page = PAGE.substitute(
        data_date=stats["data_date"], generated=generated,
        holidays=json.dumps(NYSE_HOLIDAYS), early=json.dumps(NYSE_EARLY_CLOSE),
        state=regime["overall"], state_icon=st["icon"], state_label=st["label"],
        advice=html.escape(st["advice"]), why=html.escape(why),
        index_cards="".join(_index_card(r) for r in regime["rows"]),
        liquid=stats["liquid"], breadth50=f"{stats['breadth50']:.0f}",
        rows="".join(rows), fund=_fund_table(top), scanned=stats["scanned"], setups=stats["setups"], adr_tip=ADR_TIP, earn_tip=EARN_TIP, rs_tip=RS_TIP,
        cp_tip=CP_TIP, vr_tip=VR_TIP, gap_tip=GAP_TIP, dma_tip=DMA_TIP, bo_tip=BO_TIP,
        min_price=f"{params['min_price']:g}", min_dvol=f"{params['min_dvol'] / 1e4:g}",
        top_pct=f"{100 - params['leader_pctl']:g}", min_adr=f"{params['min_adr']:g}",
        max_dist=f"{abs(params['max_dist']) * 100:g}",
        alert_banner=banner, core_n=len(core), gauges=_gauges(gauges or {}),
        barometer=_barometer(climate.classify(idx, regime, gauges or {})), special_days=_special_html(),
        noise_css=noise.CSS, noise_rule=_noise_html(),
        macro=_macro(macro_g or {}), **_manual_step1(regime),
        rule1_color=(regime.get("rule1") or {}).get("color", ""),
        rule1_verdict=html.escape((regime.get("rule1") or {}).get("verdict", "—")),
        rule1_why=html.escape((regime.get("rule1") or {}).get("why", "")), **_rate_parts(rate_recs, imp, regime, rates_mod, rate_err), pe_tip=PE_TIP, div_tip=DIV_TIP, ma200_tip=MA200_TIP, dd_tip=DD_TIP,
        core_rows="".join(_core_row(i, r, tv_layout) for i, r in enumerate(core, 1))
        or '<tr><td colspan="10">数据暂缺</td></tr>',
        index_rows="".join(_index_row(i, r, tv_layout) for i, r in enumerate(idx["rows"], 1))
        or '<tr><td colspan="9">数据暂缺</td></tr>',
        deep_color=idx["color"], deep_level=html.escape(idx["level"]),
        deep_advice=html.escape(idx.get("advice", "")), deep_summary=html.escape(idx["summary"]),
    )
    return page.replace("</style>", rs_mod.CSS + "</style>", 1)
