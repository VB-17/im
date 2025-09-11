# Image Retrieval API Database Setup Commands

## GCP Cloud SQL インスタンス作成後のデータベースセットアップ

### 1. Cloud SQL インスタンス作成（GCP管理画面）

1. [GCP Console](https://console.cloud.google.com/) → **SQL**
2. **インスタンスを作成**
3. **PostgreSQL** を選択
4. 設定例：
   - **インスタンスID**: `image-retrieval-db`
   - **パスワード**: 強力なパスワードを設定
   - **リージョン**: `asia-northeast1` (東京)
   - **マシンタイプ**: `db-f1-micro` (テスト用)
   - **ストレージ**: `SSD 10GB`

### 2. データベース作成コマンド

#### 方法1: gcloud CLI使用

```bash
# プロジェクト設定
gcloud config set project YOUR_PROJECT_ID

# インスタンス接続情報取得
gcloud sql instances describe image-retrieval-db --format="value(connectionName)"

# データベース作成
gcloud sql databases create image_retrieval_db --instance=image-retrieval-db

# ユーザー作成（オプション）
gcloud sql users create nuritashi-user --instance=image-retrieval-db --password=YOUR_PASSWORD
```

#### 方法2: Cloud SQL Proxy使用

```bash
# Cloud SQL Proxy インストール
curl -o cloud_sql_proxy https://dl.google.com/cloudsql/cloud_sql_proxy.darwin.amd64
chmod +x cloud_sql_proxy

# プロキシ起動
./cloud_sql_proxy -instances=YOUR_PROJECT_ID:asia-northeast1:image-retrieval-db=tcp:5432

# 別ターミナルでPostgreSQL接続
psql -h localhost -p 5432 -U postgres -d postgres

# データベース作成
CREATE DATABASE image_retrieval_db;
\c image_retrieval_db;

# SQLファイル実行
\i setup_database.sql
```

#### 方法3: GCP Console SQL Editor使用

1. GCP Console → **SQL** → **image-retrieval-db** → **クエリ**
2. 以下のSQLを実行：

```sql
-- データベース作成
CREATE DATABASE image_retrieval_db;
```

3. データベース選択後、`setup_database.sql`の内容を実行

### 3. 環境変数設定

```bash
# 接続名形式
export CLOUD_SQL_INSTANCE_CONNECTION_NAME="YOUR_PROJECT_ID:asia-northeast1:image-retrieval-db"
export CLOUD_SQL_DATABASE_NAME="image_retrieval_db"
export CLOUD_SQL_USER="postgres"  # または作成したユーザー
export CLOUD_SQL_PASSWORD="YOUR_PASSWORD"
```

### 4. 接続テスト

```bash
# Image Retrieval API起動
cd /Users/sasakitasuksau/Downloads/Image-Magic/image-retrieval-api
python -m src.main

# 別ターミナルでヘルスチェック
curl http://localhost:8006/health
```

### 5. トラブルシューティング

#### 接続エラーの場合

```bash
# インスタンス状態確認
gcloud sql instances describe image-retrieval-db

# 接続テスト
gcloud sql connect image-retrieval-db --user=postgres --database=image_retrieval_db
```

#### 権限エラーの場合

```bash
# ユーザー権限確認
gcloud sql users list --instance=image-retrieval-db

# 新しいユーザー作成
gcloud sql users create api-user --instance=image-retrieval-db --password=NEW_PASSWORD
```

### 6. セキュリティ設定

#### 認証済みネットワーク設定

```bash
# 特定IPからのアクセス許可
gcloud sql instances patch image-retrieval-db --authorized-networks=YOUR_IP_ADDRESS/32

# すべてのIPからのアクセス許可（テスト用のみ）
gcloud sql instances patch image-retrieval-db --authorized-networks=0.0.0.0/0
```

#### SSL接続設定

```bash
# SSL証明書ダウンロード
gcloud sql ssl-certs create client-cert client-key --instance=image-retrieval-db

# SSL接続テスト
psql "sslmode=require host=YOUR_INSTANCE_IP user=postgres dbname=image_retrieval_db"
```

### 7. バックアップ設定

```bash
# 自動バックアップ有効化
gcloud sql instances patch image-retrieval-db --backup-start-time=03:00

# 手動バックアップ作成
gcloud sql backups create --instance=image-retrieval-db --description="Initial backup"
```

### 8. 監視設定

```bash
# ログ有効化
gcloud sql instances patch image-retrieval-db --enable-bin-log

# メトリクス確認
gcloud logging read "resource.type=cloudsql_database" --limit=10
```

## 次のステップ

1. **Nuritashi API設定**: GCS設定とImage-retrieval API接続設定
2. **テスト実行**: サンプル画像での処理テスト
3. **本番デプロイ**: Cloud Runへのデプロイ準備
