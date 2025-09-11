-- Image Retrieval API Database Setup
-- Execute this SQL script after creating your Cloud SQL instance

-- 3. Create processing_results table
CREATE TABLE IF NOT EXISTS processing_results (
    key VARCHAR(255) PRIMARY KEY,
    status VARCHAR(50) NOT NULL CHECK (status IN ('processing', 'completed', 'error')),
    image_url TEXT,
    meta_data JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 4. Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_processing_results_status ON processing_results(status);
CREATE INDEX IF NOT EXISTS idx_processing_results_created_at ON processing_results(created_at);
CREATE INDEX IF NOT EXISTS idx_processing_results_updated_at ON processing_results(updated_at);

-- 5. Create function to automatically update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 6. Create trigger to automatically update updated_at
DROP TRIGGER IF EXISTS update_processing_results_updated_at ON processing_results;
CREATE TRIGGER update_processing_results_updated_at
    BEFORE UPDATE ON processing_results
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
-- 7. Insert sample data (optional - for testing)
INSERT INTO processing_results (key, status, image_url, meta_data) VALUES
('sample-key-1', 'processing', NULL, '{"processing_mode": "auto", "original_filename": "test.jpg"}'),
('sample-key-2', 'completed', 'gs://test-bucket/sample.jpg', '{"original_size": [800, 600], "target_size": [1920, 1080], "processing_time_ms": 150.5, "processing_mode": "auto"}'),
('sample-key-3', 'error', NULL, '{"error": "Processing failed", "error_timestamp": 1640995200.0}')
ON CONFLICT (key) DO NOTHING;

-- 8. Verify table structure
\d processing_results;

-- 9. Show sample data
SELECT * FROM processing_results LIMIT 5;

-- 10. Show table statistics
SELECT 
    COUNT(*) as total_records,
    COUNT(*) FILTER (WHERE status='processing') as processing_count,
    COUNT(*) FILTER (WHERE status='completed') as completed_count,
    COUNT(*) FILTER (WHERE status='error') as error_count
FROM processing_results;
