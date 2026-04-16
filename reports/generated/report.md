# 運転日報サマリー
2026-04-14 / azbil-demo / hvac-1

## 本日のサマリー
- 総イベント数は 7 件
- critical/high は 3 件
- 最多イベントは temperature_alarm

## 重要イベント（要確認）
- [high] 2026-04-14T06:03:00 temperature_alarm: Zone temperature exceeded threshold
- [high] 2026-04-14T09:10:00 temperature_alarm: Zone temperature exceeded threshold
- [critical] 2026-04-14T18:15:00 communication_error: BMS communication lost

## スケジュール動作状況
- スケジュール関連メッセージが検出されたため、定時起動/停止との整合確認が必要

## 頻出事象・傾向
- temperature_alarm: 2件

## 未解決・翌シフト引継ぎ事項
- critical/highイベントの一次確認結果を次シフトへ引き継ぐ
- 頻出イベントの根本原因調査を設備担当へ依頼する
