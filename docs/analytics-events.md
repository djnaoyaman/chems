# my Chems の行動計測

測定先は既存の `G-GKZHN40P02`。Googleタグとconfigの追加はありません。

| イベント | 発火条件 | 送る項目 |
| --- | --- | --- |
| music_play | 公式音源プレイヤーの有効な選曲でYouTubeがplayingを返した時。読み込みや再生ボタンクリックでは送らない | 公開カタログのitem_id |
| music_complete | 上記再生後、再生中にendedを受けた時。停止・一時停止・エラーからの終了は除外 | 公開カタログのitem_id |
| select_content | 利用者が作品セレクタで別の有効な作品を選んだ時 | content_type=release、公開作品のitem_id |
| share | native共有またはclipboardのPromiseが成功した時 | method=native/copy、content_type=music_guide |

再生はマウントした選曲ごとに開始・完了各1回。再開、同一状態の反復、古い選曲からの通知では増やしません。作品選択は初期表示・URL復元・プログラムによる選曲で送りません。共有は処理中の連打、キャンセル、失敗、ページ離脱後の古い完了を除外します。nativeの成功は共有APIの成功であり、相手への配送確認ではありません。

既設のvideo_open、video_seek_request、catalog_filterなどは維持し、操作要求と実再生を別の意味で扱います。イベントを単純合算しません。拡張計測のpage_view/click/scrollを再送しません。

送信先はサイトIDに固定し、標準のga-disableフラグを尊重します。検索語・自由入力・名前・URLクエリ/フラグメントは追加イベントへ送りません。page_locationはorigin+pathname、page_referrerは既存方式でクエリ/フラグメントを除きます。計測エラーでUIを止めません。

生成元はsrc/site.js、src/launch-tools.js、src/listening/。build.pyが生成物へ組み込みます。局所確認はnode --test tests/test-listening-analytics.mjs、および共有Promise・作品選択・送信パラメータのモック実行。GAの受信とキーイベント設定は別工程です。
