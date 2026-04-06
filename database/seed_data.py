"""Synthetic data generator for telecom database using Faker."""

import sqlite3
import random
from datetime import datetime, timedelta
from typing import Optional
from faker import Faker

from .schema import get_db_path, create_database

fake = Faker()
Faker.seed(42)
random.seed(42)


def seed_database(db_path: Optional[str] = None, num_customers: int = 1000) -> None:
    """
    Seed the telecom database with synthetic data.
    
    Args:
        db_path: Optional path to database file
        num_customers: Number of customers to generate
    """
    if db_path is None:
        db_path = get_db_path()
    
    # Create tables first
    create_database(db_path)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("Seeding database with synthetic data...")
    
    # Seed in order of dependencies
    seed_customer_segments(cursor)
    seed_plans(cursor)
    seed_add_ons(cursor)
    seed_promotions(cursor)
    seed_network_towers(cursor)
    seed_customers(cursor, num_customers)
    seed_addresses(cursor)
    seed_devices(cursor)
    seed_customer_addons(cursor)
    seed_calls(cursor)
    seed_messages(cursor)
    seed_data_usage(cursor)
    seed_roaming_usage(cursor)
    seed_invoices(cursor)
    seed_payments(cursor)
    seed_billing_disputes(cursor)
    seed_service_outages(cursor)
    seed_support_tickets(cursor)
    
    conn.commit()
    conn.close()
    
    print(f"Database seeded successfully with {num_customers} customers!")


def seed_customer_segments(cursor: sqlite3.Cursor) -> None:
    """Seed customer segments table."""
    segments = [
        ("Premium", "High-value customers with premium services", 15.0, 5),
        ("Business", "Business and enterprise customers", 10.0, 4),
        ("Family", "Family plan subscribers", 5.0, 3),
        ("Standard", "Regular individual customers", 0.0, 2),
        ("Budget", "Price-sensitive customers on basic plans", 0.0, 1),
    ]
    
    cursor.executemany(
        "INSERT OR IGNORE INTO customer_segments (segment_name, description, discount_percentage, priority_level) VALUES (?, ?, ?, ?)",
        segments
    )


def seed_plans(cursor: sqlite3.Cursor) -> None:
    """Seed plans table with telecom subscription plans."""
    plans = [
        ("Basic", "prepaid", 29.99, 5.0, 300, 500, 1),
        ("Standard", "postpaid", 49.99, 15.0, 600, 1000, 1),
        ("Premium", "postpaid", 79.99, 50.0, 1500, 2500, 1),
        ("Family Share", "postpaid", 99.99, 100.0, 3000, 5000, 1),
        ("Business Pro", "postpaid", 149.99, 200.0, None, None, 1),
        ("Student", "prepaid", 24.99, 10.0, 400, 750, 1),
        ("Senior", "postpaid", 34.99, 8.0, 500, 1000, 1),
        ("Unlimited Plus", "postpaid", 89.99, None, None, None, 1),
    ]
    
    cursor.executemany(
        "INSERT OR IGNORE INTO plans (plan_name, plan_type, monthly_price, data_limit_gb, call_minutes, sms_limit, is_active) VALUES (?, ?, ?, ?, ?, ?, ?)",
        plans
    )


def seed_add_ons(cursor: sqlite3.Cursor) -> None:
    """Seed add-ons table."""
    addons = [
        ("International Calling", "calling", 15.99, "Unlimited calls to 50+ countries", 1),
        ("Data Boost 5GB", "data", 10.00, "Extra 5GB data for the month", 1),
        ("Data Boost 10GB", "data", 18.00, "Extra 10GB data for the month", 1),
        ("Mobile Hotspot", "feature", 12.99, "Use phone as WiFi hotspot", 1),
        ("Device Protection", "insurance", 14.99, "Screen repair and device replacement", 1),
        ("Cloud Storage 100GB", "storage", 5.99, "Cloud backup for photos and files", 1),
        ("Streaming Bundle", "entertainment", 19.99, "Access to premium streaming services", 1),
        ("Roaming Pack", "roaming", 29.99, "Reduced rates while traveling abroad", 1),
        ("Priority Support", "support", 9.99, "24/7 priority customer service", 1),
        ("Visual Voicemail", "feature", 4.99, "Enhanced voicemail with transcription", 1),
    ]
    
    cursor.executemany(
        "INSERT OR IGNORE INTO add_ons (addon_name, addon_type, monthly_price, description, is_active) VALUES (?, ?, ?, ?, ?)",
        addons
    )


def seed_promotions(cursor: sqlite3.Cursor) -> None:
    """Seed promotions table."""
    today = datetime.now()
    
    promotions = [
        ("New Year Special", "NY2024", "percentage", 20.0, 
         (today - timedelta(days=30)).strftime("%Y-%m-%d"),
         (today + timedelta(days=60)).strftime("%Y-%m-%d"), 0, "Standard,Premium", 1),
        ("Loyalty Reward", "LOYAL50", "fixed", 50.0,
         (today - timedelta(days=60)).strftime("%Y-%m-%d"),
         (today + timedelta(days=120)).strftime("%Y-%m-%d"), 12, None, 1),
        ("Student Discount", "STUDENT25", "percentage", 25.0,
         (today - timedelta(days=90)).strftime("%Y-%m-%d"),
         (today + timedelta(days=180)).strftime("%Y-%m-%d"), 0, "Student", 1),
        ("Family Bundle", "FAMILY15", "percentage", 15.0,
         (today - timedelta(days=45)).strftime("%Y-%m-%d"),
         (today + timedelta(days=90)).strftime("%Y-%m-%d"), 0, "Family Share", 1),
        ("Upgrade Bonus", "UPGRADE100", "fixed", 100.0,
         today.strftime("%Y-%m-%d"),
         (today + timedelta(days=30)).strftime("%Y-%m-%d"), 6, "Premium,Business Pro", 1),
    ]
    
    cursor.executemany(
        "INSERT OR IGNORE INTO promotions (promotion_name, promotion_code, discount_type, discount_value, start_date, end_date, min_tenure_months, applicable_plans, is_active) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        promotions
    )


def seed_network_towers(cursor: sqlite3.Cursor) -> None:
    """Seed network towers table."""
    tower_types = ["4G LTE", "5G", "3G", "Macro Cell", "Small Cell"]
    statuses = ["active", "active", "active", "maintenance", "active"]
    
    towers = []
    cities = [
        ("New York", "NY"), ("Los Angeles", "CA"), ("Chicago", "IL"),
        ("Houston", "TX"), ("Phoenix", "AZ"), ("Philadelphia", "PA"),
        ("San Antonio", "TX"), ("San Diego", "CA"), ("Dallas", "TX"),
        ("San Jose", "CA"), ("Austin", "TX"), ("Seattle", "WA"),
        ("Denver", "CO"), ("Boston", "MA"), ("Miami", "FL"),
    ]
    
    for i in range(50):
        city, state = random.choice(cities)
        tower = (
            f"Tower-{city[:3].upper()}-{i+1:03d}",
            random.choice(tower_types),
            float(fake.latitude()),
            float(fake.longitude()),
            city,
            state,
            round(random.uniform(1.0, 10.0), 2),
            fake.date_between(start_date="-5y", end_date="today").strftime("%Y-%m-%d"),
            random.choice(statuses),
            random.randint(500, 5000)
        )
        towers.append(tower)
    
    cursor.executemany(
        "INSERT OR IGNORE INTO network_towers (tower_name, tower_type, latitude, longitude, city, state, coverage_radius_km, installation_date, status, capacity_users) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        towers
    )


def seed_customers(cursor: sqlite3.Cursor, num_customers: int) -> None:
    """Seed customers table."""
    genders = ["Male", "Female", "Non-binary", "Prefer not to say"]
    statuses = ["active"] * 85 + ["inactive"] * 5 + ["suspended"] * 5 + ["churned"] * 5
    
    customers = []
    for i in range(num_customers):
        first_name = fake.first_name()
        last_name = fake.last_name()
        join_date = fake.date_between(start_date="-5y", end_date="today")
        status = random.choice(statuses)
        churn_date = None
        if status == "churned":
            churn_date = fake.date_between(start_date=join_date, end_date="today").strftime("%Y-%m-%d")
        
        customer = (
            first_name,
            last_name,
            f"{first_name.lower()}.{last_name.lower()}{random.randint(1, 999)}@{fake.free_email_domain()}",
            fake.phone_number()[:14],
            fake.date_of_birth(minimum_age=18, maximum_age=80).strftime("%Y-%m-%d"),
            random.choice(genders),
            random.randint(1, 8),  # plan_id
            random.randint(1, 5),  # segment_id
            status,
            join_date.strftime("%Y-%m-%d"),
            churn_date
        )
        customers.append(customer)
    
    cursor.executemany(
        "INSERT INTO customers (first_name, last_name, email, phone_number, date_of_birth, gender, plan_id, segment_id, account_status, join_date, churn_date) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        customers
    )


def seed_addresses(cursor: sqlite3.Cursor) -> None:
    """Seed addresses table."""
    cursor.execute("SELECT customer_id FROM customers")
    customer_ids = [row[0] for row in cursor.fetchall()]
    
    address_types = ["home", "billing", "work"]
    addresses = []
    
    for customer_id in customer_ids:
        # Each customer gets 1-2 addresses
        num_addresses = random.randint(1, 2)
        for i in range(num_addresses):
            address = (
                customer_id,
                address_types[i] if i < len(address_types) else "home",
                fake.street_address(),
                fake.city(),
                fake.state_abbr(),
                fake.zipcode(),
                "USA",
                1 if i == 0 else 0
            )
            addresses.append(address)
    
    cursor.executemany(
        "INSERT INTO addresses (customer_id, address_type, street_address, city, state, zip_code, country, is_primary) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        addresses
    )


def seed_devices(cursor: sqlite3.Cursor) -> None:
    """Seed devices table."""
    cursor.execute("SELECT customer_id FROM customers")
    customer_ids = [row[0] for row in cursor.fetchall()]
    
    brands_models = [
        ("Apple", ["iPhone 15 Pro", "iPhone 15", "iPhone 14 Pro", "iPhone 14", "iPhone SE"]),
        ("Samsung", ["Galaxy S24 Ultra", "Galaxy S24", "Galaxy A54", "Galaxy Z Fold5", "Galaxy Z Flip5"]),
        ("Google", ["Pixel 8 Pro", "Pixel 8", "Pixel 7a", "Pixel Fold"]),
        ("OnePlus", ["12", "12R", "Open"]),
        ("Motorola", ["Edge 40 Pro", "Razr 40 Ultra", "G Power"]),
    ]
    
    devices = []
    for customer_id in customer_ids:
        if random.random() > 0.1:  # 90% have a device
            brand, models = random.choice(brands_models)
            model = random.choice(models)
            device = (
                customer_id,
                brand,
                model,
                fake.bothify(text="##############?"),  # IMEI-like
                fake.date_between(start_date="-3y", end_date="today").strftime("%Y-%m-%d"),
                round(random.uniform(299.99, 1499.99), 2),
                1
            )
            devices.append(device)
    
    cursor.executemany(
        "INSERT INTO devices (customer_id, device_brand, device_model, imei, purchase_date, purchase_price, is_active) VALUES (?, ?, ?, ?, ?, ?, ?)",
        devices
    )


def seed_customer_addons(cursor: sqlite3.Cursor) -> None:
    """Seed customer_addons junction table."""
    cursor.execute("SELECT customer_id FROM customers WHERE account_status = 'active'")
    active_customers = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT addon_id FROM add_ons")
    addon_ids = [row[0] for row in cursor.fetchall()]
    
    customer_addons = []
    for customer_id in active_customers:
        if random.random() > 0.5:  # 50% have add-ons
            num_addons = random.randint(1, 3)
            selected_addons = random.sample(addon_ids, min(num_addons, len(addon_ids)))
            
            for addon_id in selected_addons:
                start_date = fake.date_between(start_date="-1y", end_date="today")
                end_date = None
                status = "active"
                if random.random() > 0.9:  # 10% cancelled
                    end_date = fake.date_between(start_date=start_date, end_date="today").strftime("%Y-%m-%d")
                    status = "cancelled"
                
                customer_addon = (
                    customer_id,
                    addon_id,
                    start_date.strftime("%Y-%m-%d"),
                    end_date,
                    status
                )
                customer_addons.append(customer_addon)
    
    cursor.executemany(
        "INSERT INTO customer_addons (customer_id, addon_id, start_date, end_date, status) VALUES (?, ?, ?, ?, ?)",
        customer_addons
    )


def seed_calls(cursor: sqlite3.Cursor) -> None:
    """Seed calls table with call records."""
    cursor.execute("SELECT customer_id FROM customers WHERE account_status IN ('active', 'inactive')")
    customer_ids = [row[0] for row in cursor.fetchall()]
    
    call_types = ["voice", "video", "voicemail"]
    call_directions = ["outgoing", "incoming"]
    
    calls = []
    for customer_id in customer_ids:
        # Generate 10-100 calls per customer
        num_calls = random.randint(10, 100)
        for _ in range(num_calls):
            call_start = fake.date_time_between(start_date="-6m", end_date="now")
            call = (
                customer_id,
                random.choices(call_types, weights=[0.85, 0.1, 0.05])[0],
                random.choice(call_directions),
                fake.phone_number()[:14],
                call_start.strftime("%Y-%m-%d %H:%M:%S"),
                random.randint(10, 3600),  # 10 seconds to 1 hour
                round(random.uniform(0, 5.0), 2),
                1 if random.random() > 0.95 else 0  # 5% roaming
            )
            calls.append(call)
    
    cursor.executemany(
        "INSERT INTO calls (customer_id, call_type, call_direction, destination_number, call_start_time, call_duration_seconds, call_cost, is_roaming) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        calls
    )


def seed_messages(cursor: sqlite3.Cursor) -> None:
    """Seed messages table with SMS/MMS records."""
    cursor.execute("SELECT customer_id FROM customers WHERE account_status IN ('active', 'inactive')")
    customer_ids = [row[0] for row in cursor.fetchall()]
    
    message_types = ["SMS", "MMS"]
    directions = ["outgoing", "incoming"]
    
    messages = []
    for customer_id in customer_ids:
        # Generate 20-200 messages per customer
        num_messages = random.randint(20, 200)
        for _ in range(num_messages):
            sent_at = fake.date_time_between(start_date="-6m", end_date="now")
            message = (
                customer_id,
                random.choices(message_types, weights=[0.9, 0.1])[0],
                random.choice(directions),
                fake.phone_number()[:14],
                sent_at.strftime("%Y-%m-%d %H:%M:%S"),
                round(random.uniform(0, 0.5), 2),
                1 if random.random() > 0.97 else 0  # 3% roaming
            )
            messages.append(message)
    
    cursor.executemany(
        "INSERT INTO messages (customer_id, message_type, message_direction, destination_number, sent_at, message_cost, is_roaming) VALUES (?, ?, ?, ?, ?, ?, ?)",
        messages
    )


def seed_data_usage(cursor: sqlite3.Cursor) -> None:
    """Seed data_usage table."""
    cursor.execute("SELECT customer_id FROM customers WHERE account_status IN ('active', 'inactive')")
    customer_ids = [row[0] for row in cursor.fetchall()]
    
    data_records = []
    for customer_id in customer_ids:
        # Generate daily data usage for past 30 days
        for days_ago in range(30):
            usage_date = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d")
            daily_usage = random.uniform(100, 5000)  # MB
            peak_usage = daily_usage * random.uniform(0.3, 0.5)
            
            record = (
                customer_id,
                usage_date,
                round(daily_usage, 2),
                random.randint(5, 50),
                round(peak_usage, 2),
                round(daily_usage - peak_usage, 2),
                1 if random.random() > 0.98 else 0  # 2% roaming
            )
            data_records.append(record)
    
    cursor.executemany(
        "INSERT INTO data_usage (customer_id, usage_date, data_consumed_mb, session_count, peak_hour_usage_mb, off_peak_usage_mb, is_roaming) VALUES (?, ?, ?, ?, ?, ?, ?)",
        data_records
    )


def seed_roaming_usage(cursor: sqlite3.Cursor) -> None:
    """Seed roaming_usage table."""
    cursor.execute("SELECT customer_id FROM customers WHERE account_status = 'active'")
    customer_ids = [row[0] for row in cursor.fetchall()]
    
    countries = ["Canada", "Mexico", "UK", "France", "Germany", "Japan", "Australia", "Italy", "Spain", "Brazil"]
    
    roaming_records = []
    for customer_id in random.sample(customer_ids, min(100, len(customer_ids))):  # 100 customers with roaming
        num_trips = random.randint(1, 3)
        for _ in range(num_trips):
            start_date = fake.date_between(start_date="-1y", end_date="today")
            end_date = start_date + timedelta(days=random.randint(3, 14))
            
            record = (
                customer_id,
                random.choice(countries),
                start_date.strftime("%Y-%m-%d"),
                end_date.strftime("%Y-%m-%d"),
                round(random.uniform(100, 2000), 2),
                random.randint(10, 200),
                random.randint(5, 100),
                round(random.uniform(20, 200), 2)
            )
            roaming_records.append(record)
    
    cursor.executemany(
        "INSERT INTO roaming_usage (customer_id, country_visited, start_date, end_date, data_used_mb, call_minutes, sms_count, total_cost) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        roaming_records
    )


def seed_invoices(cursor: sqlite3.Cursor) -> None:
    """Seed invoices table."""
    cursor.execute("SELECT customer_id, plan_id FROM customers")
    customers = cursor.fetchall()
    
    cursor.execute("SELECT plan_id, monthly_price FROM plans")
    plan_prices = {row[0]: row[1] for row in cursor.fetchall()}
    
    payment_statuses = ["paid"] * 80 + ["pending"] * 15 + ["overdue"] * 5
    
    invoices = []
    for customer_id, plan_id in customers:
        # Generate 6 months of invoices
        for month_ago in range(6):
            billing_end = datetime.now().replace(day=1) - timedelta(days=30 * month_ago)
            billing_start = billing_end - timedelta(days=30)
            invoice_date = billing_end + timedelta(days=1)
            due_date = invoice_date + timedelta(days=21)
            
            base_amount = plan_prices.get(plan_id, 49.99)
            usage_charges = round(random.uniform(0, 30), 2)
            taxes = round((base_amount + usage_charges) * 0.08, 2)
            discounts = round(random.uniform(0, 10), 2) if random.random() > 0.7 else 0
            total = round(base_amount + usage_charges + taxes - discounts, 2)
            
            invoice = (
                customer_id,
                invoice_date.strftime("%Y-%m-%d"),
                billing_start.strftime("%Y-%m-%d"),
                billing_end.strftime("%Y-%m-%d"),
                base_amount,
                usage_charges,
                taxes,
                discounts,
                total,
                random.choice(payment_statuses),
                due_date.strftime("%Y-%m-%d")
            )
            invoices.append(invoice)
    
    cursor.executemany(
        "INSERT INTO invoices (customer_id, invoice_date, billing_period_start, billing_period_end, base_amount, usage_charges, taxes, discounts, total_amount, payment_status, due_date) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        invoices
    )


def seed_payments(cursor: sqlite3.Cursor) -> None:
    """Seed payments table."""
    cursor.execute("SELECT invoice_id, customer_id, total_amount, payment_status FROM invoices WHERE payment_status = 'paid'")
    paid_invoices = cursor.fetchall()
    
    payment_methods = ["credit_card", "debit_card", "bank_transfer", "auto_pay", "check"]
    
    payments = []
    for invoice_id, customer_id, amount, _ in paid_invoices:
        payment_date = fake.date_time_between(start_date="-6m", end_date="now")
        
        payment = (
            invoice_id,
            customer_id,
            payment_date.strftime("%Y-%m-%d %H:%M:%S"),
            amount,
            random.choice(payment_methods),
            fake.uuid4()[:20],
            "completed"
        )
        payments.append(payment)
    
    cursor.executemany(
        "INSERT INTO payments (invoice_id, customer_id, payment_date, payment_amount, payment_method, transaction_id, payment_status) VALUES (?, ?, ?, ?, ?, ?, ?)",
        payments
    )


def seed_billing_disputes(cursor: sqlite3.Cursor) -> None:
    """Seed billing_disputes table."""
    cursor.execute("SELECT invoice_id, customer_id, total_amount FROM invoices")
    invoices = cursor.fetchall()
    
    dispute_reasons = [
        "Incorrect charges",
        "Duplicate billing",
        "Service not received",
        "Unauthorized charges",
        "Billing error",
        "Promotional discount not applied"
    ]
    
    resolution_statuses = ["open", "investigating", "resolved", "rejected"]
    
    disputes = []
    # Only 2% of invoices have disputes
    for invoice_id, customer_id, total_amount in random.sample(invoices, max(1, len(invoices) // 50)):
        dispute_date = fake.date_between(start_date="-6m", end_date="today")
        status = random.choice(resolution_statuses)
        resolution_date = None
        resolution_notes = None
        
        if status in ["resolved", "rejected"]:
            resolution_date = fake.date_between(start_date=dispute_date, end_date="today").strftime("%Y-%m-%d")
            resolution_notes = "Issue investigated and " + ("credit applied" if status == "resolved" else "found valid charges")
        
        dispute = (
            invoice_id,
            customer_id,
            dispute_date.strftime("%Y-%m-%d"),
            random.choice(dispute_reasons),
            round(random.uniform(5, total_amount * 0.5), 2),
            status,
            resolution_date,
            resolution_notes
        )
        disputes.append(dispute)
    
    cursor.executemany(
        "INSERT INTO billing_disputes (invoice_id, customer_id, dispute_date, dispute_reason, disputed_amount, resolution_status, resolution_date, resolution_notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        disputes
    )


def seed_service_outages(cursor: sqlite3.Cursor) -> None:
    """Seed service_outages table."""
    cursor.execute("SELECT tower_id, city, state FROM network_towers")
    towers = cursor.fetchall()
    
    outage_types = ["planned_maintenance", "equipment_failure", "power_outage", "weather", "network_congestion"]
    causes = [
        "Scheduled software update",
        "Hardware malfunction",
        "Power grid failure",
        "Severe weather conditions",
        "High traffic volume",
        "Fiber cut",
        "Equipment overheating"
    ]
    
    outages = []
    for tower_id, city, state in random.sample(towers, min(20, len(towers))):
        start_time = fake.date_time_between(start_date="-3m", end_date="now")
        duration_hours = random.uniform(0.5, 24)
        end_time = start_time + timedelta(hours=duration_hours)
        
        outage = (
            tower_id,
            random.choice(outage_types),
            f"{city}, {state}",
            start_time.strftime("%Y-%m-%d %H:%M:%S"),
            end_time.strftime("%Y-%m-%d %H:%M:%S"),
            random.randint(100, 10000),
            random.choice(causes),
            "Service restored after troubleshooting"
        )
        outages.append(outage)
    
    cursor.executemany(
        "INSERT INTO service_outages (tower_id, outage_type, affected_area, start_time, end_time, affected_customers, cause, resolution_notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        outages
    )


def seed_support_tickets(cursor: sqlite3.Cursor) -> None:
    """Seed support_tickets table."""
    cursor.execute("SELECT customer_id FROM customers")
    customer_ids = [row[0] for row in cursor.fetchall()]
    
    categories = ["billing", "technical", "account", "network", "device", "plan_change", "general"]
    priorities = ["low", "medium", "high", "urgent"]
    statuses = ["open", "in_progress", "pending_customer", "resolved", "closed"]
    
    subjects = {
        "billing": ["Incorrect charge on bill", "Payment not reflected", "Need billing statement", "Dispute charge"],
        "technical": ["Slow internet speed", "Call drops frequently", "Cannot send SMS", "App not working"],
        "account": ["Update contact info", "Add authorized user", "Password reset", "Account verification"],
        "network": ["No signal at home", "Poor coverage in area", "Roaming issues", "5G not working"],
        "device": ["Phone not activating", "Need new SIM", "Device upgrade inquiry", "Phone damaged"],
        "plan_change": ["Upgrade plan", "Downgrade plan", "Add international", "Cancel service"],
        "general": ["General inquiry", "Feedback", "Service question", "Promotion inquiry"]
    }
    
    tickets = []
    for customer_id in random.sample(customer_ids, min(500, len(customer_ids))):
        category = random.choice(categories)
        subject = random.choice(subjects[category])
        status = random.choice(statuses)
        created_at = fake.date_time_between(start_date="-3m", end_date="now")
        
        resolved_at = None
        resolution_notes = None
        satisfaction = None
        
        if status in ["resolved", "closed"]:
            resolved_at = (created_at + timedelta(hours=random.randint(1, 72))).strftime("%Y-%m-%d %H:%M:%S")
            resolution_notes = "Issue resolved per customer request"
            satisfaction = random.randint(1, 5)
        
        ticket = (
            customer_id,
            category,
            random.choice(priorities),
            subject,
            f"Customer reported: {subject.lower()}. Details pending investigation.",
            status,
            created_at.strftime("%Y-%m-%d %H:%M:%S"),
            resolved_at,
            resolution_notes,
            random.randint(1001, 1050),  # agent_id
            satisfaction
        )
        tickets.append(ticket)
    
    cursor.executemany(
        "INSERT INTO support_tickets (customer_id, ticket_category, ticket_priority, subject, description, status, created_at, resolved_at, resolution_notes, agent_id, satisfaction_rating) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        tickets
    )


if __name__ == "__main__":
    seed_database()
