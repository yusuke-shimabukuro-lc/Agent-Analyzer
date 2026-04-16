# analytics-agent

AI分析システムの初期構成です。現在は Strands Agents + Bedrock を前提に、Planner / Analyzer / Evaluator / Reporter のワークフローでHTML レポートまで生成する構成になっています。

## フォルダ構成

最初に、リポジトリ全体の構成を示します。

```text
analytics-agent/
├── data/                        入力データ
│   ├── 10002/                   建物IDごとのイベントログフォルダ
│   │   ├── 10002-20260323eventlog.csv
│   │   ├── 10002-20260324eventlog.csv
│   │   └── ...
├── reports/                      
│   └── generated/               
│       ├── analysis.json        
│       ├── report.html          Reporter が生成する最終HTMLレポート
│       └── analyzer_artifacts/  ☆中間CSV・plot・txtなどの保存先
├── src/                         
│   ├── agents/                  各エージェントの定義：Planner / Analyzer / Evaluator / Reporter
│   ├── orchestrators/           実行フローの組み立て
│   ├── prompts/                 各エージェントに渡すプロンプト
│   ├── schemas/                 入出力や状態のデータ構造
│   ├── tools/                   エージェントが利用するツール
│   ├── utils/                   
│   └── config.py                設定と環境変数の読み込み
├── run_workflow.py              実行ファイル
├── requirements.txt             
└── README.md                    
```

## ローカル環境でのセットアップ

1. Python 仮想環境を作成して有効化する

```bash
python3 -m venv venv
source venv/bin/activate
```

2. 依存パッケージをインストールする

```bash
pip install -r requirements.txt
```

3. `.env.example` を `.env` としてコピーし、必要な値を設定する

```bash
cp .env.example .env
```

## 起動方法

建物IDごとのデータフォルダと、分析対象の日付範囲を指定して起動します。

```bash
python run_workflow.py --show-progress --data-dir data/10002 --date-from 2026-03-23 --date-to 2026-03-29
```

指定する引数:

- `--data-dir`: 対象となる建物IDフォルダ
- `--date-from`: 分析開始日
- `--date-to`: 分析終了日
- `--show-progress`: graph の進行状況を表示するかどうか

生成物:

- `reports/generated/analysis.json`
- `reports/generated/report.html`
- `reports/generated/analyzer_artifacts/*`

## マルチエージェントの流れ

このシステムは、4つの役割を持つエージェントが連携しながら処理を進めます。基本は `Planner -> Analyzer -> Evaluator -> Reporter` の順に進みますが、分析が不十分な場合は `Evaluator` の指摘をもとに `Analyzer` へ差し戻して再実行します。

- `Planner`: 分析をステップに分けて計画する。必要に応じてデータの確認を行う。
- `Analyzer`: 分析ステップを1つずつ実行し、各ステップの中間結果を artifact フォルダに保存する。保存されたファイルのパスや概要は、後続の処理で再利用される。
- `Evaluator`: Analyzerの各ステップの分析結果がPlannerからの分析計画どおりに沿っているか確認する。
- `Reporter`: 分析結果をもとに最終的な HTML レポートを作る


```text
Start
  |
  v
Planner
  tools: run_planner_python
         - データセットの構造確認
         - 列や日時の簡易確認
  |
  v
Analyzer
  tools: run_data_processing_python / run_plot_python / run_analysis_python
         - 集計結果を CSV として保存
         - 可視化を HTML として保存
         - 考察文を TXT として保存
  |
  v
Evaluator
  tools: get_artifact_metadata / run_evaluator_python
         - 生成済み artifact の要約確認
         - 保存済み成果物の検証
  |
  +--> verdict = sufficient --------------------> Reporter --> End
  |                                              tools: get_artifact_metadata / run_reporter_python
  |                                                     - artifact の要約確認
  |                                                     - レポート用の根拠抽出
  |
  +--> verdict = insufficient
         |
         +--> retry_count < max_retries -------> Analyzer
         |
         +--> retry_count >= max_retries ------> Reporter --> End
```


- うまく分析できていれば、そのまま `Reporter` に進む
- 不足があれば、`Evaluator` の指摘を持って `Analyzer` に戻る
- リトライ上限に達した場合は、その時点の結果で `Reporter` に進む

## 追加機能の検討

今後の拡張候補として、たとえば次のような機能を検討しています。

- `Supervisor` の導入
  - ワークフロー全体を俯瞰し、Planner / Analyzer / Evaluator / Reporter の呼び出し方針を調整する役割
  - リトライの判断や、追加分析の要否をより高いレベルで制御する役割
  - 分析対象や分析量が大きい場合に、どの役割へどの作業を分担するかを決める役割
- `RAG` の導入
  - 設備運用やログ解釈に必要なドメイン知識を検索・参照できるようにする仕組み
  - マニュアル、設備仕様書、過去の報告書などから関連知識を抽出して、分析や考察に反映する仕組み
