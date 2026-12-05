# Beacon 自動化（業種×地域LP＋納品）

## 構成
1. `gen_lp.py` … `config.py` の業種×地域から `michishirube/beacon/**` とサイトマップを生成（`INDEXED_AREAS` 以外は noindex）
2. Stripe 決済完了 → Supabase Edge Function `beacon-webhook`（署名検証）→ GitHub Actions `beacon-fulfill`
3. `worker/run_order.py` … Stripe から注文取得 → Places API → PDF → Resend でメール送付 → PaymentIntent に `beacon_delivered` を記録（再送防止）
4. 失敗時は購入者へ送らず、`OWNER_EMAIL` に通知

## 設定（人が行う作業）
- Stripe Payment Link に項目追加: テキスト `store_name`(店舗名) / `store_address`(住所) / `competitor`(競合・任意)
- Stripe 制限付きキー: Checkout Sessions 読取, PaymentIntents 読取・書込 → GitHub Secrets `STRIPE_SECRET_KEY`
- GitHub Secrets: `GOOGLE_PLACES_API_KEY`, `RESEND_API_KEY`, `MAIL_FROM`(認証済みドメイン), `OWNER_EMAIL`
- Supabase: `supabase functions deploy beacon-webhook --no-verify-jwt`、シークレット `STRIPE_WEBHOOK_SECRET`, `GITHUB_TOKEN`
- Stripe Webhook に Function URL を登録（checkout.session.completed）

## 確認
- テストモードで決済 → Actions の実行ログ・メール受信を確認
- 手動再実行: Actions → beacon-fulfill → Run workflow（session_id）
