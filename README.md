# E-Commerce ETL Pipeline — Azure Data Factory

A simple end-to-end ETL pipeline using **Azure Data Factory (ADF)** that fetches real product data from the **[DummyJSON API](https://dummyjson.com/)** (free, no API key), uploads it to **Azure Blob Storage**, transforms it using an **ADF Data Flow**, and loads the results into **Azure SQL Database** for querying.

## What is Azure Data Factory?

**Azure Data Factory (ADF)** is Azure's cloud-based ETL/ELT orchestration service. It provides:
- **Pipelines** — Workflows that orchestrate data movement and transformation
- **Activities** — Individual steps in a pipeline (Copy Data, Data Flow, Stored Procedure, etc.)
- **Data Flows** — Visual, code-free data transformations (runs on Spark under the hood)
- **Linked Services** — Connection configurations to data sources (like connection strings)
- **Datasets** — Pointers to the data you want to use (table, file, etc.)
- **Triggers** — Schedule or event-based pipeline execution

Think of it as a **visual pipeline builder** — no code required for the ADF part.

## Architecture

```
DummyJSON API (free)                    Azure Cloud
┌──────────┐      ┌─────────────────────────────────────────────────────────────┐
│ Products │      │                                                             │
│ & Users  │      │  ┌────────────────┐        ┌──────────────────┐             │
│ (JSON)   │────▶│  │ Blob Storage   │───────▶│ Azure Data       │             │
│          │      │  │ (raw-data/     │  Copy  │ Factory Pipeline │             │
└──────────┘      │  │  orders/*.csv) │ Activity│                 │             │
                  │  └────────────────┘        └────────┬─────────┘             │
 fetch_data.py    │     ▲ upload                        │                       │
 (Python script)  │     │                               ▼                       │
                  │  ┌──┴──────────┐           ┌──────────────────┐             │
                  │  │ Local       │           │ ADF Data Flow    │             │
                  │  │ Machine     │           │ (Transform &     │             │
                  │  └─────────────┘           │  Enrich)         │             │
                  │                            └────────┬─────────┘             │
                  │                                     │                       │
                  │              ┌───────────────────────┼────────────┐         │
                  │              ▼                       ▼            ▼         │
                  │     ┌──────────────┐  ┌───────────────┐  ┌────────────┐     │
                  │     │ enriched_    │  │ daily_        │  │ category_  │     │
                  │     │ orders       │  │ summary       │  │ & product_ │     │
                  │     │ (SQL Table)  │  │ (SQL Table)   │  │ summary    │     │
                  │     └──────────────┘  └───────────────┘  └────────────┘     │
                  │              │                                              │
                  │              ▼                                              │
                  │     ┌──────────────────┐                                    │
                  │     │ BI / Reporting   │                                    │
                  │     │ (SQL queries)    │                                    │
                  │     └──────────────────┘                                    │
                  └─────────────────────────────────────────────────────────────┘
```

## What the Pipeline Does

### 1. **Fetch & Upload** (Python → Blob Storage)
- Fetches **real product data** (50 products) and **real user data** (30 users) from `dummyjson.com`
- Generates realistic e-commerce orders (configurable count, default 500)
- Saves as CSV and uploads to Azure Blob Storage container `raw-data/orders/`

### 2. **Copy to Staging** (ADF Copy Activity)
- ADF reads CSV files from Blob Storage
- Loads raw data into a staging table (`staging_orders`) in Azure SQL Database
- The staging table is created upfront (Step 4) with loose `NVARCHAR` types, matching the raw CSV — real typing happens later in the Data Flow's `CastTypes` step

### 3. **Transform & Enrich** (ADF Data Flow)
- Casts columns to correct types
- Adds derived columns:
  - `order_year`, `order_month`, `order_day`, `day_name`
  - `price_tier` (Budget / Mid-Range / Premium / Luxury)
  - `order_size` (Single / Small / Bulk)
  - `has_discount` (true/false)
  - `profit_estimate` (30% of total)
  - `rating_tier` (Excellent / Good / Average / Below Average)
- Produces **4 output tables**:
  - `enriched_orders` — full enriched fact table
  - `daily_summary` — aggregated by date, category, region
  - `category_summary` — aggregated by category
  - `product_summary` — aggregated by product

### 4. **Query / BI** (Azure SQL Database)
- Query with any SQL tool (Azure Data Studio, SSMS, DBeaver)
- Or connect Power BI, Tableau, Metabase directly to Azure SQL

## Data Source

Uses the **[DummyJSON API](https://dummyjson.com/)** — a free REST API:
- **No API key required**
- `/products` — 50 real-looking products across 20+ categories
- `/users` — 30 users with names, addresses, and cities

## Prerequisites

- An **Azure account** (free tier — [sign up](https://azure.microsoft.com/free/))
- **Python 3.11+** on your local machine
- **Azure CLI** (optional, for scripted setup)

## Project Structure

```
azure-adf-pipeline/
├── fetch_data.py                        # Python: DummyJSON API → CSV → Blob Storage
├── adf_pipeline/
│   ├── pipeline_definition.json         # ADF Pipeline definition (reference)
│   ├── dataflow_transform.json          # ADF Data Flow definition (reference)
│   └── linked_services.json             # Linked Services & Datasets (reference)
├── sql/
│   └── create_tables.sql                # Azure SQL Database schema
├── requirements.txt                     # Python dependencies
└── README.md
```

> **Note:** The JSON files in `adf_pipeline/` are **reference definitions**. You build the actual pipeline in the ADF visual editor (Azure Portal). The JSON files show you exactly what to configure.

---

# Step-by-Step Setup (Azure Portal)

## Step 1: Create an Azure Account

1. Go to https://azure.microsoft.com/free/ and click **"Start free"**
2. Sign in with a Microsoft account (or create one)
3. You get **$200 free credit** for 30 days + 12 months of free services
4. Sign in to the **Azure Portal** at https://portal.azure.com/

---

## Step 2: Create a Resource Group

A Resource Group is a container for all your Azure resources (like an AWS region folder).

1. Go to **Azure Portal** → search **"Resource groups"** → click it
2. Click **"+ Create"**
3. Fill in:
   - **Subscription**: Your subscription
   - **Resource group name**: `ecommerce-adf-rg`
   - **Region**: `East US` (or closest to you)
4. Click **"Review + create"** → **"Create"**

---

## Step 3: Create a Storage Account (Blob Storage)

1. Search **"Storage accounts"** → click it → **"+ Create"**
2. Fill in:
   - **Resource group**: `ecommerce-adf-rg`
   - **Storage account name**: `ecommerceadfdata` (must be globally unique — add your initials, e.g., `ecommerceadfrv`)
   - **Region**: `East US`
   - **Performance**: Standard
   - **Redundancy**: LRS (Locally-redundant — cheapest)
3. Click **"Review + create"** → **"Create"**
4. Go to the new storage account → **"Containers"** (left sidebar)
5. Click **"+ Container"** → Name: `raw-data` → Click **"Create"**

### Get the Connection String

1. In the storage account → **"Access keys"** (left sidebar under Security + networking)
2. Click **"Show"** next to key1
3. Copy the **Connection string** — you'll need this for `fetch_data.py`

---

## Step 4: Create Azure SQL Database

1. Search **"SQL databases"** → click it → **"+ Create"**
2. Fill in:
   - **Resource group**: `ecommerce-adf-rg`
   - **Database name**: `ecommerce_analytics`
   - **Server**: Click **"Create new"**
     - **Server name**: `ecommerce-adf-server` (must be globally unique)
     - **Location**: `East US`
     - **Authentication**: Use SQL authentication
     - **Server admin login**: `adminuser`
     - **Password**: Choose a strong password (save it!)
     - Click **"OK"**
   - **Want to use SQL elastic pool**: No
   - **Workload environment**: Development
   - **Compute + storage**: Click **"Configure database"**
     - Select **Basic** (5 DTUs — cheapest, ~$5/month)
     - Click **"Apply"**
3. Click **"Review + create"** → **"Create"**
4. Wait until deployment completes (~2-3 minutes)

### Configure Firewall

1. Go to the **SQL Server** (not the database) → **"Networking"** (left sidebar)
2. Under **"Public network access"**: Select **"Selected networks"**
3. Under **"Firewall rules"**: Click **"+ Add your client IPv4 address"**
4. Also check: **"Allow Azure services and resources to access this server"** → Toggle **ON**
5. Click **"Save"**

### Create the Tables

1. Go to the **SQL database** (`ecommerce_analytics`) → **"Query editor"** (left sidebar)
2. Log in with `adminuser` and your password
3. Paste the contents of `sql/create_tables.sql` into the query editor
4. Click **"Run"**
5. You should see: "Query succeeded" for all CREATE TABLE statements

> **Note:** `sql/create_tables.sql` now creates **all 5 tables** up front — `staging_orders` plus the four output tables (`enriched_orders`, `daily_summary`, `category_summary`, `product_summary`). Pre-creating `staging_orders` here (rather than relying on the Copy Activity's auto-create) is what lets the Data Flow's source transformation resolve its schema correctly in Step 8 — auto-create only happens *after* the pipeline has run at least once, which is too late for building/validating the Data Flow.

---

## Step 5: Create the Data Factory

1. Search **"Data factories"** → click it → **"+ Create"**
2. Fill in:
   - **Resource group**: `ecommerce-adf-rg`
   - **Name**: `ecommerce-adf` (must be globally unique — add your initials)
   - **Region**: `East US`
   - **Version**: V2
3. Leave Git configuration as **"Configure Git later"**
4. Click **"Review + create"** → **"Create"**
5. After deployment → Click **"Go to resource"** → **"Launch Studio"**

This opens the **ADF Studio** — the visual pipeline editor.

---

## Step 6: Create Linked Services (in ADF Studio)

Linked Services are like connection configs — they tell ADF how to connect to Blob Storage and Azure SQL.

### Linked Service 1: Blob Storage

1. In ADF Studio → click **"Manage"** (wrench icon, left sidebar) → **"Linked services"**
2. Click **"+ New"**
3. Search **"Azure Blob Storage"** → select it → **"Continue"**
4. Fill in:
   - **Name**: `AzureBlobStorageLinkedService`
   - **Authentication method**: Account key
   - **Storage account name**: Select your storage account (`ecommerceadfdata`)
5. Click **"Test connection"** → should show "Connection successful"
6. Click **"Create"**

### Linked Service 2: Azure SQL Database

1. Click **"+ New"** again
2. Search **"Azure SQL Database"** → select it → **"Continue"**
3. Fill in:
   - **Name**: `AzureSqlDatabaseLinkedService`
   - **Server name**: Select your server (`ecommerce-adf-server`)
   - **Database name**: `ecommerce_analytics`
   - **Authentication type**: Choose based on how you created the database:

   **Option A: Microsoft Entra (Azure AD) authentication** (if you used the default)
   - **Authentication type**: Select **"System Assigned Managed Identity"**
   - Before testing, you must **grant ADF access** to the SQL database:
     1. Go to **Azure Portal** → your SQL database → **"Query editor"**
     2. Log in with your Microsoft account
     3. Run this SQL (replace `ecommerce-adf` with your Data Factory name):
        ```sql
        CREATE USER [ecommerce-adf] FROM EXTERNAL PROVIDER;
        ALTER ROLE db_datareader ADD MEMBER [ecommerce-adf];
        ALTER ROLE db_datawriter ADD MEMBER [ecommerce-adf];
        ALTER ROLE db_ddladmin ADD MEMBER [ecommerce-adf];
        ```
     4. Go back to ADF → **"Test connection"** → should show "Connection successful"

   **Option B: SQL authentication** (username + password)
   - **Authentication type**: **SQL authentication**
   - **User name**: `adminuser`
   - **Password**: Your password

4. Click **"Test connection"** → should show "Connection successful"
5. Click **"Create"**

---

## Step 7: Create Datasets (in ADF Studio)

Datasets point to the specific data (table, file) in each Linked Service.

### Dataset 1: Blob CSV

1. In ADF Studio → click **"Author"** (pencil icon) → **"+"** → **"Dataset"**
2. Search **"Azure Blob Storage"** → select it → **"Continue"**
3. Select format: **"DelimitedText" (CSV)** → **"Continue"**
4. Fill in:
   - **Name**: `BlobCSVDataset`
   - **Linked service**: `AzureBlobStorageLinkedService`
   - **File path**: Container = `raw-data`, Directory = `orders`
   - Check **"First row as header"**
5. Click **"OK"**

### Dataset 2: Azure SQL Staging Table

1. **"+"** → **"Dataset"** → search **"Azure SQL Database"** → **"Continue"**
2. Fill in:
   - **Name**: `AzureSqlStagingDataset`
   - **Linked service**: `AzureSqlDatabaseLinkedService`
   - **Table name**: `dbo.staging_orders` (already created in Step 4)
3. Click **"OK"**

### Datasets 3–6: Output Tables

Repeat for each output table:

| Dataset Name | Table Name |
|---|---|
| `AzureSqlEnrichedOrdersDataset` | `dbo.enriched_orders` |
| `AzureSqlDailySummaryDataset` | `dbo.daily_summary` |
| `AzureSqlCategorySummaryDataset` | `dbo.category_summary` |
| `AzureSqlProductSummaryDataset` | `dbo.product_summary` |

For each: **"+"** → **"Dataset"** → **"Azure SQL Database"** → set name and table → **"OK"**

---

## Step 8: Create the Data Flow (in ADF Studio)

The Data Flow does the transformation — no code needed, just drag-and-drop.

1. In ADF Studio → **"Author"** → **"+"** → **"Data flow"**
2. Name it: `TransformSalesDataFlow`

### Add Source

1. Click **"Add Source"** in the canvas
2. **Source dataset**: `AzureSqlStagingDataset`
3. Name: `StagingOrders`
4. Go to the **Projection** tab → click **"Import schema"** to pull in the 20 columns from `staging_orders` (this only works because the table already exists from Step 4 — if you skip Step 4, this comes back empty and every expression below will fail validation with "not present in current context")

### Add Derived Column (Cast Types)

1. Click the **"+"** on the StagingOrders → select **"Derived Column"**
2. Name: `CastTypes`
3. Add these column expressions:
   - `unit_price` → `toDecimal(unit_price, 12, 2)`
   - `quantity` → `toInteger(quantity)`
   - `subtotal` → `toDecimal(subtotal, 12, 2)`
   - `discount_pct` → `toInteger(discount_pct)`
   - `discount_amount` → `toDecimal(discount_amount, 12, 2)`
   - `total_amount` → `toDecimal(total_amount, 12, 2)`
   - `product_rating` → `toDecimal(product_rating, 3, 1)`
   - `product_id` → `toInteger(product_id)`
   - `order_date` → `toDate(order_date, 'yyyy-MM-dd')`
   - `order_timestamp` → `toTimestamp(order_timestamp)`

### Add Derived Column (Enrich)

1. Click **"+"** on CastTypes → **"Derived Column"**
2. Name: `AddDerivedColumns`
3. Add these columns:
   - `order_year` → `year(order_date)`
   - `order_month` → `month(order_date)`
   - `order_day` → `dayOfMonth(order_date)`
   - `day_name` → `case(dayOfWeek(order_date)==1,'Sunday',dayOfWeek(order_date)==2,'Monday',dayOfWeek(order_date)==3,'Tuesday',dayOfWeek(order_date)==4,'Wednesday',dayOfWeek(order_date)==5,'Thursday',dayOfWeek(order_date)==6,'Friday','Saturday')`
   - `price_tier` → `case(unit_price<20,'Budget',unit_price<100,'Mid-Range',unit_price<500,'Premium','Luxury')`
   - `order_size` → `case(quantity==1,'Single',quantity<=3,'Small','Bulk')`
   - `has_discount` → `iif(discount_pct>0,true(),false())`
   - `profit_estimate` → `round(total_amount*0.30,2)`
   - `rating_tier` → `case(product_rating>=4.5,'Excellent',product_rating>=4.0,'Good',product_rating>=3.0,'Average','Below Average')`

### Add Sinks (4 outputs)

From the `AddDerivedColumns` step, add the **Enriched Orders** sink:
1. Click **"+"** → **"Sink"**
2. Name: `SinkEnrichedOrders`
3. Dataset: `AzureSqlEnrichedOrdersDataset`
4. Settings → Pre SQL: `TRUNCATE TABLE enriched_orders`

Then add 3 **Aggregate** steps branching from `AddDerivedColumns`:

**Daily Summary:**
1. **"+"** on AddDerivedColumns → **"Aggregate"**
2. Name: `AggDailySummary`
3. Group by: `order_date`, `category`, `region`
4. Aggregates: `count(1) as total_orders`, `round(sum(total_amount),2) as total_revenue`, etc.
5. **"+"** → **"Sink"** → `AzureSqlDailySummaryDataset` → Pre SQL: `TRUNCATE TABLE daily_summary`

**Category Summary:**
1. **"+"** on AddDerivedColumns → **"Aggregate"**
2. Name: `AggCategorySummary`
3. Group by: `category`
4. Add aggregates (see `dataflow_transform.json` for exact expressions)
5. **"+"** → **"Sink"** → `AzureSqlCategorySummaryDataset`

**Product Summary:**
1. **"+"** on AddDerivedColumns → **"Aggregate"**
2. Name: `AggProductSummary`
3. Group by: `product_id`, `product_name`, `category`, `brand`, `product_rating`, `rating_tier`
4. Add aggregates
5. **"+"** → **"Sink"** → `AzureSqlProductSummaryDataset`

> **Tip:** Refer to `adf_pipeline/dataflow_transform.json` for all exact expressions and aggregation formulas.

---

## Step 9: Create the Pipeline (in ADF Studio)

1. In ADF Studio → **"Author"** → **"+"** → **"Pipeline"**
2. Name it: `EcommerceSalesETL`

### Add Copy Activity

1. From the Activities panel → drag **"Copy data"** onto the canvas
2. Name: `CopyRawCSVToStaging`
3. **Source** tab:
   - Source dataset: `BlobCSVDataset`
   - **File path type**: **Wildcard file path**
   - **Wildcard folder path**: `raw-data/orders`
   - **Wildcard file name**: `*.csv`
   - (needed because `fetch_data.py` generates a new timestamped filename each run — a fixed single filename won't pick up new files)
4. **Sink** tab:
   - Sink dataset: `AzureSqlStagingDataset`
   - Pre-copy script: `IF OBJECT_ID('staging_orders', 'U') IS NOT NULL TRUNCATE TABLE staging_orders`
   - Table option: **None** (the table already exists from Step 4, so there's nothing to auto-create)

### Add Data Flow Activity

1. Drag **"Data flow"** onto the canvas
2. Name: `TransformAndEnrich`
3. **Settings** tab:
   - Data flow: `TransformSalesDataFlow`
   - Compute size: 8 cores, General
4. **Connect** the Copy Activity → Data Flow (drag the green arrow)

### Publish

1. Click **"Publish all"** (top bar) → **"Publish"**

---

## Step 10: Run the Pipeline

### 10a. Upload Data to Blob Storage

On your **local machine**:

```bash
# Install Python dependencies
pip install -r requirements.txt

# Generate and upload 500 orders
python fetch_data.py \
    --connection-string "<your-storage-connection-string>" \
    --container raw-data \
    --orders 500

# Or test locally first (no Azure needed)
python fetch_data.py --local-only --orders 10
```

### 10b. Trigger the ADF Pipeline

1. In ADF Studio → open `EcommerceSalesETL` pipeline
2. Click **"Add trigger"** → **"Trigger now"**
3. Click **"OK"**
4. Go to **"Monitor"** (gauge icon, left sidebar) → **"Pipeline runs"**
5. Wait for the run to complete (~3-5 minutes)
6. You should see:
   - `CopyRawCSVToStaging` — ✅ Succeeded (copies CSV to staging table)
   - `TransformAndEnrich` — ✅ Succeeded (transforms and loads 4 tables)

### Optional: Schedule Trigger

To run the pipeline automatically:
1. Click **"Add trigger"** → **"New/Edit"**
2. Select **"New"**
3. **Type**: Schedule
4. **Recurrence**: Every 1 day (or any interval)
5. Click **"OK"** → **"Publish all"**

---

## Step 11: Verify the Results

### Check Azure SQL Data

1. Go to **Azure Portal** → your SQL database → **"Query editor"**
2. Log in with your admin credentials
3. Run these queries:

```sql
-- Count rows in each table
SELECT 'enriched_orders' AS tbl, COUNT(*) AS cnt FROM enriched_orders
UNION ALL SELECT 'daily_summary', COUNT(*) FROM daily_summary
UNION ALL SELECT 'category_summary', COUNT(*) FROM category_summary
UNION ALL SELECT 'product_summary', COUNT(*) FROM product_summary;

-- Top 5 products by revenue
SELECT product_name, category, price_tier,
       COUNT(*) AS orders, SUM(total_amount) AS revenue
FROM enriched_orders
WHERE order_status = 'completed'
GROUP BY product_name, category, price_tier
ORDER BY revenue DESC
OFFSET 0 ROWS FETCH NEXT 5 ROWS ONLY;

-- Revenue by day of week
SELECT day_name, COUNT(*) AS orders,
       SUM(total_amount) AS revenue,
       AVG(total_amount) AS avg_order_value
FROM enriched_orders
WHERE order_status = 'completed'
GROUP BY day_name
ORDER BY revenue DESC;

-- Category return rates
SELECT category,
       COUNT(*) AS total_orders,
       SUM(CASE WHEN order_status = 'returned' THEN 1 ELSE 0 END) AS returns,
       ROUND(100.0 * SUM(CASE WHEN order_status = 'returned' THEN 1 ELSE 0 END)
             / COUNT(*), 1) AS return_rate_pct
FROM enriched_orders
GROUP BY category
ORDER BY return_rate_pct DESC;

-- Discount impact
SELECT has_discount, COUNT(*) AS orders,
       AVG(total_amount) AS avg_order_value,
       SUM(total_amount) AS total_revenue
FROM enriched_orders
WHERE order_status = 'completed'
GROUP BY has_discount;
```

---

## Cleanup (After Demo)

To avoid charges, delete the **Resource Group** — this deletes everything inside it:

1. Go to **Azure Portal** → **"Resource groups"**
2. Click `ecommerce-adf-rg`
3. Click **"Delete resource group"**
4. Type the resource group name to confirm → **"Delete"**

That's it — all resources (Storage, SQL, ADF) are deleted in one step.

## Cost Estimate

| Service | Pricing | Est. Demo Cost |
|---------|---------|----------------|
| **Storage Account** (LRS) | Free tier (5 GB) | $0 |
| **Azure SQL** (Basic, 5 DTU) | ~$5/month | ~$0.17/day |
| **Data Factory** (pipeline runs) | First 5K activities free | $0 |
| **Data Flow** (Spark cluster) | ~$0.25/vCore-hour, ~3 min | ~$0.10/run |
| **Total** | | **~$0.30 for a single demo run** |

> **Tip:** Azure SQL Basic is the biggest ongoing cost. Delete the resource group as soon as you're done to stop charges.

## Key ADF Concepts for Students

| Concept | What It Is | In This Project |
|---------|-----------|-----------------|
| **Pipeline** | A workflow of activities | `EcommerceSalesETL` — runs Copy then Data Flow |
| **Activity** | A single step in a pipeline | Copy Activity, Data Flow Activity |
| **Linked Service** | Connection to a data store | Blob Storage connection, SQL Database connection |
| **Dataset** | Pointer to specific data | CSV files in Blob, SQL tables |
| **Data Flow** | Visual Spark transformation | `TransformSalesDataFlow` — enriches & aggregates |
| **Trigger** | Starts a pipeline (schedule/event) | Manual or scheduled daily |
| **Copy Activity** | Moves data between stores | Blob CSV → SQL staging table |
| **Derived Column** | Adds/modifies columns | price_tier, rating_tier, profit_estimate |
| **Aggregate** | GROUP BY operations | Daily summary, Category summary |
| **Sink** | Output destination | 4 Azure SQL tables |
