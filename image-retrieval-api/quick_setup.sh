#!/bin/bash
# Quick Database Setup Script for Image Retrieval API

set -e  # Exit on any error

echo "=== Image Retrieval API Database Setup ==="

# Configuration
PROJECT_ID="${GCP_PROJECT_ID:-your-project-id}"
REGION="${CLOUD_SQL_REGION:-asia-northeast1}"
INSTANCE_NAME="${CLOUD_SQL_INSTANCE_NAME:-image-retrieval-db}"
DATABASE_NAME="${CLOUD_SQL_DATABASE_NAME:-image_retrieval_db}"
DB_USER="${CLOUD_SQL_USER:-postgres}"
DB_PASSWORD="${CLOUD_SQL_PASSWORD:-your-password}"

echo "Configuration:"
echo "  Project ID: $PROJECT_ID"
echo "  Region: $REGION"
echo "  Instance: $INSTANCE_NAME"
echo "  Database: $DATABASE_NAME"
echo "  User: $DB_USER"
echo ""

# Check if gcloud is installed
if ! command -v gcloud &> /dev/null; then
    echo "Error: gcloud CLI is not installed"
    echo "Please install gcloud CLI: https://cloud.google.com/sdk/docs/install"
    exit 1
fi

# Check if project is set
if [ "$PROJECT_ID" = "your-project-id" ]; then
    echo "Error: Please set GCP_PROJECT_ID environment variable"
    echo "Example: export GCP_PROJECT_ID=my-project-123"
    exit 1
fi

# Set project
echo "Setting project to $PROJECT_ID..."
gcloud config set project $PROJECT_ID

# Check if instance exists
echo "Checking if Cloud SQL instance exists..."
if ! gcloud sql instances describe $INSTANCE_NAME &> /dev/null; then
    echo "Error: Cloud SQL instance '$INSTANCE_NAME' not found"
    echo "Please create the instance in GCP Console first:"
    echo "https://console.cloud.google.com/sql"
    exit 1
fi

# Create database
echo "Creating database '$DATABASE_NAME'..."
gcloud sql databases create $DATABASE_NAME --instance=$INSTANCE_NAME || {
    echo "Database might already exist, continuing..."
}

# Create user (optional)
echo "Creating user '$DB_USER'..."
gcloud sql users create $DB_USER --instance=$INSTANCE_NAME --password=$DB_PASSWORD || {
    echo "User might already exist, continuing..."
}

# Get connection name
CONNECTION_NAME=$(gcloud sql instances describe $INSTANCE_NAME --format="value(connectionName)")
echo "Connection name: $CONNECTION_NAME"

# Download Cloud SQL Proxy
echo "Downloading Cloud SQL Proxy..."
if [ ! -f cloud_sql_proxy ]; then
    curl -o cloud_sql_proxy https://dl.google.com/cloudsql/cloud_sql_proxy.darwin.amd64
    chmod +x cloud_sql_proxy
fi

# Start Cloud SQL Proxy in background
echo "Starting Cloud SQL Proxy..."
./cloud_sql_proxy -instances=$CONNECTION_NAME=tcp:5432 &
PROXY_PID=$!

# Wait for proxy to start
sleep 5

# Check if psql is available
if ! command -v psql &> /dev/null; then
    echo "Error: psql is not installed"
    echo "Please install PostgreSQL client"
    kill $PROXY_PID
    exit 1
fi

# Execute SQL setup
echo "Executing database setup..."
PGPASSWORD=$DB_PASSWORD psql -h localhost -p 5432 -U $DB_USER -d $DATABASE_NAME -f setup_database.sql

# Stop proxy
echo "Stopping Cloud SQL Proxy..."
kill $PROXY_PID

# Set environment variables
echo ""
echo "=== Environment Variables ==="
echo "Add these to your environment:"
echo ""
echo "export CLOUD_SQL_INSTANCE_CONNECTION_NAME=\"$CONNECTION_NAME\""
echo "export CLOUD_SQL_DATABASE_NAME=\"$DATABASE_NAME\""
echo "export CLOUD_SQL_USER=\"$DB_USER\""
echo "export CLOUD_SQL_PASSWORD=\"$DB_PASSWORD\""
echo ""

echo "=== Setup Complete ==="
echo "Database '$DATABASE_NAME' is ready!"
echo "You can now start the Image Retrieval API with:"
echo "  python -m src.main"
