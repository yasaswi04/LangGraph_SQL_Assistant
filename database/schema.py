"""SQLite database schema for telecom domain with 15 tables."""

import sqlite3
import os
from typing import Optional
from pathlib import Path


def get_db_path() -> str:
    """Get the database file path."""
    base_dir = Path(__file__).parent.parent
    return str(base_dir / "database" / "telecom.db")


def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """
    Get a connection to the SQLite database.
    
    Args:
        db_path: Optional path to database file
        
    Returns:
        SQLite connection object
    """
    if db_path is None:
        db_path = get_db_path()
    
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def create_database(db_path: Optional[str] = None) -> None:
    """
    Create the telecom database with all tables.
    
    Args:
        db_path: Optional path to database file
    """
    if db_path is None:
        db_path = get_db_path()
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Enable foreign keys
    cursor.execute("PRAGMA foreign_keys = ON")
    
    # =========================================
    # CUSTOMER CATEGORY TABLES
    # =========================================
    
    # 1. Customer Segments - categorization of customers
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customer_segments (
            segment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_name TEXT NOT NULL UNIQUE,
            description TEXT,
            discount_percentage REAL DEFAULT 0,
            priority_level INTEGER DEFAULT 1
        )
    """)
    
    # 2. Plans - subscription plans
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS plans (
            plan_id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_name TEXT NOT NULL UNIQUE,
            plan_type TEXT NOT NULL,
            monthly_price REAL NOT NULL,
            data_limit_gb REAL,
            call_minutes INTEGER,
            sms_limit INTEGER,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 3. Customers - core customer information
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT UNIQUE,
            phone_number TEXT UNIQUE NOT NULL,
            date_of_birth DATE,
            gender TEXT,
            plan_id INTEGER,
            segment_id INTEGER,
            account_status TEXT DEFAULT 'active',
            join_date DATE NOT NULL,
            churn_date DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id),
            FOREIGN KEY (segment_id) REFERENCES customer_segments(segment_id)
        )
    """)
    
    # 4. Addresses - customer addresses
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS addresses (
            address_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            address_type TEXT DEFAULT 'home',
            street_address TEXT NOT NULL,
            city TEXT NOT NULL,
            state TEXT NOT NULL,
            zip_code TEXT NOT NULL,
            country TEXT DEFAULT 'USA',
            is_primary INTEGER DEFAULT 1,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        )
    """)
    
    # =========================================
    # PRODUCT CATEGORY TABLES
    # =========================================
    
    # 5. Devices - phones and equipment
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS devices (
            device_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            device_brand TEXT NOT NULL,
            device_model TEXT NOT NULL,
            imei TEXT UNIQUE,
            purchase_date DATE,
            purchase_price REAL,
            is_active INTEGER DEFAULT 1,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        )
    """)
    
    # 6. Add-ons - additional services
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS add_ons (
            addon_id INTEGER PRIMARY KEY AUTOINCREMENT,
            addon_name TEXT NOT NULL UNIQUE,
            addon_type TEXT NOT NULL,
            monthly_price REAL NOT NULL,
            description TEXT,
            is_active INTEGER DEFAULT 1
        )
    """)
    
    # 7. Customer Add-ons - junction table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customer_addons (
            customer_addon_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            addon_id INTEGER NOT NULL,
            start_date DATE NOT NULL,
            end_date DATE,
            status TEXT DEFAULT 'active',
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
            FOREIGN KEY (addon_id) REFERENCES add_ons(addon_id)
        )
    """)
    
    # 8. Promotions - marketing promotions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS promotions (
            promotion_id INTEGER PRIMARY KEY AUTOINCREMENT,
            promotion_name TEXT NOT NULL,
            promotion_code TEXT UNIQUE,
            discount_type TEXT NOT NULL,
            discount_value REAL NOT NULL,
            start_date DATE NOT NULL,
            end_date DATE NOT NULL,
            min_tenure_months INTEGER DEFAULT 0,
            applicable_plans TEXT,
            is_active INTEGER DEFAULT 1
        )
    """)
    
    # =========================================
    # USAGE CATEGORY TABLES
    # =========================================
    
    # 9. Calls - call records
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS calls (
            call_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            call_type TEXT NOT NULL,
            call_direction TEXT NOT NULL,
            destination_number TEXT,
            call_start_time TIMESTAMP NOT NULL,
            call_duration_seconds INTEGER NOT NULL,
            call_cost REAL DEFAULT 0,
            is_roaming INTEGER DEFAULT 0,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        )
    """)
    
    # 10. Messages - SMS/MMS records
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            message_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            message_type TEXT NOT NULL,
            message_direction TEXT NOT NULL,
            destination_number TEXT,
            sent_at TIMESTAMP NOT NULL,
            message_cost REAL DEFAULT 0,
            is_roaming INTEGER DEFAULT 0,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        )
    """)
    
    # 11. Data Usage - internet data consumption
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS data_usage (
            usage_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            usage_date DATE NOT NULL,
            data_consumed_mb REAL NOT NULL,
            session_count INTEGER DEFAULT 1,
            peak_hour_usage_mb REAL DEFAULT 0,
            off_peak_usage_mb REAL DEFAULT 0,
            is_roaming INTEGER DEFAULT 0,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        )
    """)
    
    # 12. Roaming Usage - international roaming
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS roaming_usage (
            roaming_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            country_visited TEXT NOT NULL,
            start_date DATE NOT NULL,
            end_date DATE,
            data_used_mb REAL DEFAULT 0,
            call_minutes INTEGER DEFAULT 0,
            sms_count INTEGER DEFAULT 0,
            total_cost REAL DEFAULT 0,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        )
    """)
    
    # =========================================
    # BILLING CATEGORY TABLES
    # =========================================
    
    # 13. Invoices - monthly bills
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS invoices (
            invoice_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            invoice_date DATE NOT NULL,
            billing_period_start DATE NOT NULL,
            billing_period_end DATE NOT NULL,
            base_amount REAL NOT NULL,
            usage_charges REAL DEFAULT 0,
            taxes REAL DEFAULT 0,
            discounts REAL DEFAULT 0,
            total_amount REAL NOT NULL,
            payment_status TEXT DEFAULT 'pending',
            due_date DATE NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        )
    """)
    
    # 14. Payments - payment records
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL,
            customer_id INTEGER NOT NULL,
            payment_date TIMESTAMP NOT NULL,
            payment_amount REAL NOT NULL,
            payment_method TEXT NOT NULL,
            transaction_id TEXT UNIQUE,
            payment_status TEXT DEFAULT 'completed',
            FOREIGN KEY (invoice_id) REFERENCES invoices(invoice_id),
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        )
    """)
    
    # 15. Billing Disputes - customer disputes
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS billing_disputes (
            dispute_id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL,
            customer_id INTEGER NOT NULL,
            dispute_date DATE NOT NULL,
            dispute_reason TEXT NOT NULL,
            disputed_amount REAL NOT NULL,
            resolution_status TEXT DEFAULT 'open',
            resolution_date DATE,
            resolution_notes TEXT,
            FOREIGN KEY (invoice_id) REFERENCES invoices(invoice_id),
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        )
    """)
    
    # =========================================
    # SUPPORT CATEGORY TABLES
    # =========================================
    
    # 16. Network Towers - cell tower infrastructure
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS network_towers (
            tower_id INTEGER PRIMARY KEY AUTOINCREMENT,
            tower_name TEXT NOT NULL,
            tower_type TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            city TEXT NOT NULL,
            state TEXT NOT NULL,
            coverage_radius_km REAL,
            installation_date DATE,
            status TEXT DEFAULT 'active',
            capacity_users INTEGER
        )
    """)
    
    # 17. Service Outages - network outage records
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS service_outages (
            outage_id INTEGER PRIMARY KEY AUTOINCREMENT,
            tower_id INTEGER,
            outage_type TEXT NOT NULL,
            affected_area TEXT NOT NULL,
            start_time TIMESTAMP NOT NULL,
            end_time TIMESTAMP,
            affected_customers INTEGER,
            cause TEXT,
            resolution_notes TEXT,
            FOREIGN KEY (tower_id) REFERENCES network_towers(tower_id)
        )
    """)
    
    # 18. Support Tickets - customer support requests
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS support_tickets (
            ticket_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            ticket_category TEXT NOT NULL,
            ticket_priority TEXT DEFAULT 'medium',
            subject TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'open',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP,
            resolution_notes TEXT,
            agent_id INTEGER,
            satisfaction_rating INTEGER,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        )
    """)
    
    # Create indexes for better query performance
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_customers_plan ON customers(plan_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_customers_segment ON customers(segment_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_customers_status ON customers(account_status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_calls_customer ON calls(customer_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_calls_date ON calls(call_start_time)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_messages_customer ON messages(customer_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_data_usage_customer ON data_usage(customer_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_data_usage_date ON data_usage(usage_date)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_invoices_customer ON invoices(customer_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_invoices_status ON invoices(payment_status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_payments_invoice ON payments(invoice_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_tickets_customer ON support_tickets(customer_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_tickets_status ON support_tickets(status)")
    
    conn.commit()
    conn.close()
    
    print(f"Database created successfully at: {db_path}")


def get_table_names(db_path: Optional[str] = None) -> list:
    """
    Get list of all table names in the database.
    
    Args:
        db_path: Optional path to database file
        
    Returns:
        List of table names
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [row[0] for row in cursor.fetchall()]
    conn.close()
    return tables


def get_table_schema(table_name: str, db_path: Optional[str] = None) -> list:
    """
    Get schema information for a specific table.
    
    Args:
        table_name: Name of the table
        db_path: Optional path to database file
        
    Returns:
        List of column information tuples
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute(f"PRAGMA table_info({table_name})")
    schema = cursor.fetchall()
    conn.close()
    return schema


if __name__ == "__main__":
    create_database()
