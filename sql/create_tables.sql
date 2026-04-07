-- ============================================
-- Azure ADF Pipeline — Azure SQL Database Schema
-- ============================================
-- Run this against your Azure SQL Database to create
-- the target tables for the pipeline.
--
-- Usage (sqlcmd):
--   sqlcmd -S <server>.database.windows.net -d ecommerce_analytics -U admin -P <password> -i create_tables.sql
--
-- Or paste into Azure Data Studio / SSMS / Azure Portal Query Editor
-- ============================================

-- Enriched orders table (main fact table)
CREATE TABLE enriched_orders (
    order_id            NVARCHAR(64) PRIMARY KEY,
    customer_id         NVARCHAR(32) NOT NULL,
    customer_name       NVARCHAR(128),
    customer_city       NVARCHAR(128),
    order_date          DATE NOT NULL,
    order_timestamp     DATETIME2,
    product_id          INT,
    product_name        NVARCHAR(256),
    brand               NVARCHAR(128),
    category            NVARCHAR(64),
    unit_price          DECIMAL(12, 2),
    quantity            INT,
    subtotal            DECIMAL(12, 2),
    discount_pct        INT DEFAULT 0,
    discount_amount     DECIMAL(12, 2) DEFAULT 0,
    total_amount        DECIMAL(12, 2),
    payment_method      NVARCHAR(32),
    region              NVARCHAR(32),
    order_status        NVARCHAR(16),
    product_rating      DECIMAL(3, 1),
    order_year          INT,
    order_month         INT,
    order_day           INT,
    day_name            NVARCHAR(16),
    price_tier          NVARCHAR(16),
    order_size          NVARCHAR(8),
    has_discount        BIT DEFAULT 0,
    profit_estimate     DECIMAL(12, 2),
    rating_tier         NVARCHAR(16),
    loaded_at           DATETIME2 DEFAULT GETUTCDATE()
);

-- Daily sales summary (aggregated by date, category, region)
CREATE TABLE daily_summary (
    id                  INT IDENTITY(1,1) PRIMARY KEY,
    order_date          DATE NOT NULL,
    category            NVARCHAR(64),
    region              NVARCHAR(32),
    total_orders        INT,
    total_revenue       DECIMAL(14, 2),
    avg_order_value     DECIMAL(12, 2),
    total_units_sold    INT,
    total_discounts     DECIMAL(12, 2),
    estimated_profit    DECIMAL(14, 2),
    unique_customers    INT,
    loaded_at           DATETIME2 DEFAULT GETUTCDATE()
);

-- Category performance summary
CREATE TABLE category_summary (
    id                  INT IDENTITY(1,1) PRIMARY KEY,
    category            NVARCHAR(64) NOT NULL,
    total_orders        INT,
    total_revenue       DECIMAL(14, 2),
    avg_order_value     DECIMAL(12, 2),
    avg_discount_pct    DECIMAL(5, 2),
    total_units_sold    INT,
    unique_customers    INT,
    unique_products     INT,
    loaded_at           DATETIME2 DEFAULT GETUTCDATE()
);

-- Product performance summary
CREATE TABLE product_summary (
    id                  INT IDENTITY(1,1) PRIMARY KEY,
    product_id          INT,
    product_name        NVARCHAR(256),
    category            NVARCHAR(64),
    times_ordered       INT,
    total_revenue       DECIMAL(14, 2),
    avg_selling_price   DECIMAL(12, 2),
    total_units_sold    INT,
    brand               NVARCHAR(128),
    api_rating          DECIMAL(3, 1),
    rating_tier         NVARCHAR(16),
    loaded_at           DATETIME2 DEFAULT GETUTCDATE()
);

-- Indexes for common queries
CREATE INDEX idx_orders_date ON enriched_orders(order_date);
CREATE INDEX idx_orders_category ON enriched_orders(category);
CREATE INDEX idx_orders_status ON enriched_orders(order_status);
CREATE INDEX idx_orders_customer ON enriched_orders(customer_id);
CREATE INDEX idx_daily_date ON daily_summary(order_date);
CREATE INDEX idx_daily_category ON daily_summary(category);
CREATE INDEX idx_product_category ON product_summary(category);
