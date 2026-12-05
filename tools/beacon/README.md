# Beacon 自動化（業種×地域LP＋納品）

**現状（2026-12-05）: 納品の自動化は休止中。** 注文が入るまでは手動納品。Google Cloud の課金設定（Places APIキー作成）は注文が入り始めてから行う方針。登録済みGitHub Secrets: STRIPE_SECRET_KEY / OWNER_EMAIL / MAIL_FROM（※MAIL_FROMは送信ドメイン mail.gn-kamakura.com に合わせて要修正）。未登録: GOOGLE_PLACES_API_KEY / RESEND_API_KEY（Resendの mail.gn-kamakura.com はDNS未設定）。

## 構成
1. `gen_lp.py` … `config.py` の業種×地域から `michishirube/beacon/**` とサイトマップを生成（`INDEXED_AREAS` 以外は noindex）
2. Stripe 決済完了 → Supabase Edge Function `beacon-webhook`（署名検証）→ GitHub Actions `beacon-fulfill`
3. `worker/run_order.py` … Stripe から注文取得 → Places API → PDF → Resend でメール送付 → PaymentIntent に `beacon_delivered` を記録（再送防止）
4. 失敗時は購入者へ送らず、`OWNER_EMAIL` に通知

## 設定（人が行う作業）
- Stripe Payment Link「ミチシルベ Beacon」には入力項目（店舗名・住所・気になる競合店名(任意)）が設定済み。ワーカーはラベル文字列（「店舗名」「住所」「競合」を含む）で読むので、ラベルを変える場合は run_order.py も更新
- Stripe 制限付きキー: Checkout Sessions 読取, PaymentIntents 読取・書込 → GitHub Secrets `STRIPE_SECRET_KEY`
- GitHub Secrets: `GOOGLE_PLACES_API_KEY`, `RESEND_API_KEY`, `MAIL_FROM`(認証済みドメイン), `OWNER_EMAIL`
- Supabase: `supabase functions deploy beacon-webhook --no-verify-jwt`、シークレット `BEACON_STRIPE_WEBHOOK_SECRET`, `BEACON_GITHUB_TOKEN`（honshitsu の既存 stripe-webhook と名前が衝突しないよう BEACON_ 接頭辞）
- Stripe Webhook に Function URL を登録（checkout.session.completed）

## 確認
- テストモードで決済 → Actions の実行ログ・メール受信を確認
- 手動再実行: Actions → beacon-fulfill → Run workflow（session_id）

## Google Maps Platform 規約メモ（2026-12-05 時点で確認）
- Places API の Content は place_id 以外、事前取得・保存・キャッシュ不可（緯度経度は最大30日）。本ワーカーはデータを保存せず、PDFのみ生成する。
- 地図なしで Places のデータを表示する場合は Google ロゴによる帰属表示が必要。現状のPDFは文字表記（「データ提供: Google Maps」）のみで、**ロゴ表示は未対応**。
- 納品PDFが「保存・再配布」に当たるかは規約文言上グレー。本格販売前に Google への確認または専門家の判断を推奨。
