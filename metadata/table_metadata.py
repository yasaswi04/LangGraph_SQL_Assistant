"""Comprehensive metadata for telecom database tables."""

from typing import Dict, List, Any, Optional


TABLE_METADATA: Dict[str, Dict[str, Any]] = {
    # =========================================
    # CUSTOMER CATEGORY TABLES
    # =========================================
    
    "customer_segments": {
        "description": "Customer segmentation categories for marketing and service differentiation. Used to classify customers by value tier and determine discounts/priority.",
        "columns": {
            "segment_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the segment",
                "is_pk": True,
                "sample_values": [1, 2, 3, 4, 5]
            },
            "segment_name": {
                "type": "TEXT",
                "description": "Name of the customer segment",
                "sample_values": ["Premium", "Business", "Family", "Standard", "Budget"]
            },
            "description": {
                "type": "TEXT",
                "description": "Detailed description of the segment characteristics"
            },
            "discount_percentage": {
                "type": "REAL",
                "description": "Default discount percentage for this segment",
                "sample_values": [0.0, 5.0, 10.0, 15.0]
            },
            "priority_level": {
                "type": "INTEGER",
                "description": "Support priority level (1=lowest, 5=highest)",
                "sample_values": [1, 2, 3, 4, 5]
            }
        },
        "relationships": [],
        "common_queries": [
            "List all customer segments",
            "Find segments with highest discounts",
            "Count customers per segment"
        ]
    },
    
    "plans": {
        "description": "Telecom subscription plans with pricing, data limits, and call/SMS allowances. Core table for customer subscriptions.",
        "columns": {
            "plan_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the plan",
                "is_pk": True
            },
            "plan_name": {
                "type": "TEXT",
                "description": "Marketing name of the plan",
                "sample_values": ["Basic", "Standard", "Premium", "Family Share", "Business Pro", "Unlimited Plus"]
            },
            "plan_type": {
                "type": "TEXT",
                "description": "Type of billing: prepaid or postpaid",
                "sample_values": ["prepaid", "postpaid"]
            },
            "monthly_price": {
                "type": "REAL",
                "description": "Monthly subscription cost in USD",
                "sample_values": [29.99, 49.99, 79.99, 99.99, 149.99]
            },
            "data_limit_gb": {
                "type": "REAL",
                "description": "Monthly data allowance in GB (NULL means unlimited)",
                "sample_values": [5.0, 15.0, 50.0, 100.0, None]
            },
            "call_minutes": {
                "type": "INTEGER",
                "description": "Monthly call minutes allowance (NULL means unlimited)",
                "sample_values": [300, 600, 1500, None]
            },
            "sms_limit": {
                "type": "INTEGER",
                "description": "Monthly SMS limit (NULL means unlimited)",
                "sample_values": [500, 1000, 2500, None]
            },
            "is_active": {
                "type": "INTEGER",
                "description": "Whether plan is currently offered (1=active, 0=discontinued)"
            },
            "created_at": {
                "type": "TIMESTAMP",
                "description": "When the plan was created"
            }
        },
        "relationships": [
            {"table": "customers", "type": "one_to_many", "key": "plan_id"}
        ],
        "common_queries": [
            "List all available plans with prices",
            "Find the most expensive plan",
            "Show plans with unlimited data",
            "Compare plan features"
        ]
    },
    
    "customers": {
        "description": "Core customer information including personal details, subscription, and account status. Central table linked to most other tables.",
        "columns": {
            "customer_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the customer",
                "is_pk": True
            },
            "first_name": {
                "type": "TEXT",
                "description": "Customer's first name"
            },
            "last_name": {
                "type": "TEXT",
                "description": "Customer's last name"
            },
            "email": {
                "type": "TEXT",
                "description": "Customer's email address (unique)",
                "is_sensitive": True
            },
            "phone_number": {
                "type": "TEXT",
                "description": "Customer's primary phone number (unique)",
                "is_sensitive": True
            },
            "date_of_birth": {
                "type": "DATE",
                "description": "Customer's date of birth"
            },
            "gender": {
                "type": "TEXT",
                "description": "Customer's gender",
                "sample_values": ["Male", "Female", "Non-binary", "Prefer not to say"]
            },
            "plan_id": {
                "type": "INTEGER",
                "description": "Foreign key to current subscription plan",
                "fk": "plans.plan_id"
            },
            "segment_id": {
                "type": "INTEGER",
                "description": "Foreign key to customer segment",
                "fk": "customer_segments.segment_id"
            },
            "account_status": {
                "type": "TEXT",
                "description": "Current account status",
                "sample_values": ["active", "inactive", "suspended", "churned"]
            },
            "join_date": {
                "type": "DATE",
                "description": "Date customer joined the service"
            },
            "churn_date": {
                "type": "DATE",
                "description": "Date customer left (NULL if still active)"
            },
            "created_at": {
                "type": "TIMESTAMP",
                "description": "Record creation timestamp"
            }
        },
        "relationships": [
            {"table": "plans", "type": "many_to_one", "key": "plan_id"},
            {"table": "customer_segments", "type": "many_to_one", "key": "segment_id"},
            {"table": "addresses", "type": "one_to_many", "key": "customer_id"},
            {"table": "devices", "type": "one_to_many", "key": "customer_id"},
            {"table": "calls", "type": "one_to_many", "key": "customer_id"},
            {"table": "messages", "type": "one_to_many", "key": "customer_id"},
            {"table": "data_usage", "type": "one_to_many", "key": "customer_id"},
            {"table": "invoices", "type": "one_to_many", "key": "customer_id"},
            {"table": "support_tickets", "type": "one_to_many", "key": "customer_id"}
        ],
        "common_queries": [
            "Count total active customers",
            "Find customers who churned this month",
            "List customers by plan type",
            "Find high-value customers",
            "Calculate customer tenure"
        ]
    },
    
    "addresses": {
        "description": "Customer address information for billing and service delivery. Supports multiple addresses per customer.",
        "columns": {
            "address_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the address",
                "is_pk": True
            },
            "customer_id": {
                "type": "INTEGER",
                "description": "Foreign key to customer",
                "fk": "customers.customer_id"
            },
            "address_type": {
                "type": "TEXT",
                "description": "Type of address",
                "sample_values": ["home", "billing", "work"]
            },
            "street_address": {
                "type": "TEXT",
                "description": "Street address line"
            },
            "city": {
                "type": "TEXT",
                "description": "City name"
            },
            "state": {
                "type": "TEXT",
                "description": "State abbreviation",
                "sample_values": ["CA", "TX", "NY", "FL", "IL"]
            },
            "zip_code": {
                "type": "TEXT",
                "description": "ZIP/postal code"
            },
            "country": {
                "type": "TEXT",
                "description": "Country (default: USA)"
            },
            "is_primary": {
                "type": "INTEGER",
                "description": "Whether this is the primary address (1=yes, 0=no)"
            }
        },
        "relationships": [
            {"table": "customers", "type": "many_to_one", "key": "customer_id"}
        ],
        "common_queries": [
            "Find customers by city",
            "Count customers by state",
            "List addresses for a customer"
        ]
    },
    
    # =========================================
    # PRODUCT CATEGORY TABLES
    # =========================================
    
    "devices": {
        "description": "Customer devices including phones, tablets, and other equipment purchased or registered with the service.",
        "columns": {
            "device_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the device",
                "is_pk": True
            },
            "customer_id": {
                "type": "INTEGER",
                "description": "Foreign key to customer",
                "fk": "customers.customer_id"
            },
            "device_brand": {
                "type": "TEXT",
                "description": "Device manufacturer",
                "sample_values": ["Apple", "Samsung", "Google", "OnePlus", "Motorola"]
            },
            "device_model": {
                "type": "TEXT",
                "description": "Specific model name",
                "sample_values": ["iPhone 15 Pro", "Galaxy S24 Ultra", "Pixel 8 Pro"]
            },
            "imei": {
                "type": "TEXT",
                "description": "International Mobile Equipment Identity (unique device identifier)",
                "is_sensitive": True
            },
            "purchase_date": {
                "type": "DATE",
                "description": "Date device was purchased"
            },
            "purchase_price": {
                "type": "REAL",
                "description": "Purchase price in USD",
                "sample_values": [299.99, 599.99, 999.99, 1299.99]
            },
            "is_active": {
                "type": "INTEGER",
                "description": "Whether device is currently active on network"
            }
        },
        "relationships": [
            {"table": "customers", "type": "many_to_one", "key": "customer_id"}
        ],
        "common_queries": [
            "Most popular device brands",
            "Average device price by brand",
            "Count devices per customer",
            "Find customers with premium devices"
        ]
    },
    
    "add_ons": {
        "description": "Additional services customers can subscribe to beyond their base plan, such as international calling, extra data, or device protection.",
        "columns": {
            "addon_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the add-on",
                "is_pk": True
            },
            "addon_name": {
                "type": "TEXT",
                "description": "Name of the add-on service",
                "sample_values": ["International Calling", "Data Boost 5GB", "Device Protection", "Streaming Bundle"]
            },
            "addon_type": {
                "type": "TEXT",
                "description": "Category of add-on",
                "sample_values": ["calling", "data", "feature", "insurance", "entertainment", "roaming"]
            },
            "monthly_price": {
                "type": "REAL",
                "description": "Monthly cost in USD",
                "sample_values": [4.99, 9.99, 14.99, 19.99]
            },
            "description": {
                "type": "TEXT",
                "description": "Detailed description of the add-on"
            },
            "is_active": {
                "type": "INTEGER",
                "description": "Whether add-on is currently available"
            }
        },
        "relationships": [
            {"table": "customer_addons", "type": "one_to_many", "key": "addon_id"}
        ],
        "common_queries": [
            "List all available add-ons",
            "Most popular add-ons",
            "Revenue from add-ons"
        ]
    },
    
    "customer_addons": {
        "description": "Junction table linking customers to their subscribed add-on services with subscription dates and status.",
        "columns": {
            "customer_addon_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the subscription",
                "is_pk": True
            },
            "customer_id": {
                "type": "INTEGER",
                "description": "Foreign key to customer",
                "fk": "customers.customer_id"
            },
            "addon_id": {
                "type": "INTEGER",
                "description": "Foreign key to add-on",
                "fk": "add_ons.addon_id"
            },
            "start_date": {
                "type": "DATE",
                "description": "When customer subscribed to add-on"
            },
            "end_date": {
                "type": "DATE",
                "description": "When subscription ended (NULL if active)"
            },
            "status": {
                "type": "TEXT",
                "description": "Subscription status",
                "sample_values": ["active", "cancelled", "expired"]
            }
        },
        "relationships": [
            {"table": "customers", "type": "many_to_one", "key": "customer_id"},
            {"table": "add_ons", "type": "many_to_one", "key": "addon_id"}
        ],
        "common_queries": [
            "Customers with specific add-on",
            "Add-on subscription counts",
            "Recently cancelled add-ons"
        ]
    },
    
    "promotions": {
        "description": "Marketing promotions and discount offers with validity periods and eligibility criteria.",
        "columns": {
            "promotion_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the promotion",
                "is_pk": True
            },
            "promotion_name": {
                "type": "TEXT",
                "description": "Name of the promotion"
            },
            "promotion_code": {
                "type": "TEXT",
                "description": "Unique promo code for redemption",
                "sample_values": ["NY2024", "LOYAL50", "STUDENT25"]
            },
            "discount_type": {
                "type": "TEXT",
                "description": "Type of discount",
                "sample_values": ["percentage", "fixed"]
            },
            "discount_value": {
                "type": "REAL",
                "description": "Discount amount (percentage or fixed USD)"
            },
            "start_date": {
                "type": "DATE",
                "description": "Promotion start date"
            },
            "end_date": {
                "type": "DATE",
                "description": "Promotion end date"
            },
            "min_tenure_months": {
                "type": "INTEGER",
                "description": "Minimum customer tenure required"
            },
            "applicable_plans": {
                "type": "TEXT",
                "description": "Comma-separated list of eligible plan names"
            },
            "is_active": {
                "type": "INTEGER",
                "description": "Whether promotion is currently active"
            }
        },
        "relationships": [],
        "common_queries": [
            "Active promotions",
            "Promotions ending soon",
            "Best available discounts"
        ]
    },
    
    # =========================================
    # USAGE CATEGORY TABLES
    # =========================================
    
    "calls": {
        "description": "Call Detail Records (CDR) tracking all voice and video calls made by customers including duration, cost, and roaming status.",
        "columns": {
            "call_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the call record",
                "is_pk": True
            },
            "customer_id": {
                "type": "INTEGER",
                "description": "Foreign key to customer who made/received the call",
                "fk": "customers.customer_id"
            },
            "call_type": {
                "type": "TEXT",
                "description": "Type of call",
                "sample_values": ["voice", "video", "voicemail"]
            },
            "call_direction": {
                "type": "TEXT",
                "description": "Whether call was made or received",
                "sample_values": ["outgoing", "incoming"]
            },
            "destination_number": {
                "type": "TEXT",
                "description": "Phone number called or received from",
                "is_sensitive": True
            },
            "call_start_time": {
                "type": "TIMESTAMP",
                "description": "When the call started"
            },
            "call_duration_seconds": {
                "type": "INTEGER",
                "description": "Duration of call in seconds"
            },
            "call_cost": {
                "type": "REAL",
                "description": "Cost of the call in USD"
            },
            "is_roaming": {
                "type": "INTEGER",
                "description": "Whether call was made while roaming (1=yes, 0=no)"
            }
        },
        "relationships": [
            {"table": "customers", "type": "many_to_one", "key": "customer_id"}
        ],
        "common_queries": [
            "Total call minutes per customer",
            "Average call duration",
            "Peak calling hours",
            "Customers with highest call volume",
            "Roaming call analysis"
        ]
    },
    
    "messages": {
        "description": "SMS and MMS message records for all customers including message type, direction, and costs.",
        "columns": {
            "message_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the message",
                "is_pk": True
            },
            "customer_id": {
                "type": "INTEGER",
                "description": "Foreign key to customer",
                "fk": "customers.customer_id"
            },
            "message_type": {
                "type": "TEXT",
                "description": "Type of message",
                "sample_values": ["SMS", "MMS"]
            },
            "message_direction": {
                "type": "TEXT",
                "description": "Whether message was sent or received",
                "sample_values": ["outgoing", "incoming"]
            },
            "destination_number": {
                "type": "TEXT",
                "description": "Phone number messaged",
                "is_sensitive": True
            },
            "sent_at": {
                "type": "TIMESTAMP",
                "description": "When the message was sent"
            },
            "message_cost": {
                "type": "REAL",
                "description": "Cost of the message in USD"
            },
            "is_roaming": {
                "type": "INTEGER",
                "description": "Whether message was sent while roaming"
            }
        },
        "relationships": [
            {"table": "customers", "type": "many_to_one", "key": "customer_id"}
        ],
        "common_queries": [
            "Message count per customer",
            "SMS vs MMS ratio",
            "Messaging trends over time"
        ]
    },
    
    "data_usage": {
        "description": "Daily internet data consumption records for customers including peak/off-peak breakdown and roaming data.",
        "columns": {
            "usage_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the usage record",
                "is_pk": True
            },
            "customer_id": {
                "type": "INTEGER",
                "description": "Foreign key to customer",
                "fk": "customers.customer_id"
            },
            "usage_date": {
                "type": "DATE",
                "description": "Date of data usage"
            },
            "data_consumed_mb": {
                "type": "REAL",
                "description": "Total data consumed in megabytes"
            },
            "session_count": {
                "type": "INTEGER",
                "description": "Number of data sessions"
            },
            "peak_hour_usage_mb": {
                "type": "REAL",
                "description": "Data used during peak hours (9AM-9PM)"
            },
            "off_peak_usage_mb": {
                "type": "REAL",
                "description": "Data used during off-peak hours"
            },
            "is_roaming": {
                "type": "INTEGER",
                "description": "Whether data was used while roaming"
            }
        },
        "relationships": [
            {"table": "customers", "type": "many_to_one", "key": "customer_id"}
        ],
        "common_queries": [
            "Average daily data usage",
            "Customers exceeding data limits",
            "Data usage trends",
            "Heavy data users",
            "Peak vs off-peak usage patterns"
        ]
    },
    
    "roaming_usage": {
        "description": "International roaming records when customers travel abroad, tracking data, calls, SMS, and associated costs.",
        "columns": {
            "roaming_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the roaming record",
                "is_pk": True
            },
            "customer_id": {
                "type": "INTEGER",
                "description": "Foreign key to customer",
                "fk": "customers.customer_id"
            },
            "country_visited": {
                "type": "TEXT",
                "description": "Country where roaming occurred",
                "sample_values": ["Canada", "Mexico", "UK", "France", "Japan"]
            },
            "start_date": {
                "type": "DATE",
                "description": "Start date of roaming period"
            },
            "end_date": {
                "type": "DATE",
                "description": "End date of roaming period"
            },
            "data_used_mb": {
                "type": "REAL",
                "description": "Data consumed while roaming in MB"
            },
            "call_minutes": {
                "type": "INTEGER",
                "description": "Call minutes used while roaming"
            },
            "sms_count": {
                "type": "INTEGER",
                "description": "SMS messages sent while roaming"
            },
            "total_cost": {
                "type": "REAL",
                "description": "Total roaming charges in USD"
            }
        },
        "relationships": [
            {"table": "customers", "type": "many_to_one", "key": "customer_id"}
        ],
        "common_queries": [
            "Popular roaming destinations",
            "Average roaming costs",
            "Customers with highest roaming charges"
        ]
    },
    
    # =========================================
    # BILLING CATEGORY TABLES
    # =========================================
    
    "invoices": {
        "description": "Monthly billing invoices for customers including base charges, usage fees, taxes, and payment status.",
        "columns": {
            "invoice_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the invoice",
                "is_pk": True
            },
            "customer_id": {
                "type": "INTEGER",
                "description": "Foreign key to customer",
                "fk": "customers.customer_id"
            },
            "invoice_date": {
                "type": "DATE",
                "description": "Date invoice was generated"
            },
            "billing_period_start": {
                "type": "DATE",
                "description": "Start of billing period"
            },
            "billing_period_end": {
                "type": "DATE",
                "description": "End of billing period"
            },
            "base_amount": {
                "type": "REAL",
                "description": "Base plan charges in USD"
            },
            "usage_charges": {
                "type": "REAL",
                "description": "Additional usage charges"
            },
            "taxes": {
                "type": "REAL",
                "description": "Tax amount"
            },
            "discounts": {
                "type": "REAL",
                "description": "Discounts applied"
            },
            "total_amount": {
                "type": "REAL",
                "description": "Total invoice amount"
            },
            "payment_status": {
                "type": "TEXT",
                "description": "Current payment status",
                "sample_values": ["paid", "pending", "overdue"]
            },
            "due_date": {
                "type": "DATE",
                "description": "Payment due date"
            }
        },
        "relationships": [
            {"table": "customers", "type": "many_to_one", "key": "customer_id"},
            {"table": "payments", "type": "one_to_many", "key": "invoice_id"},
            {"table": "billing_disputes", "type": "one_to_many", "key": "invoice_id"}
        ],
        "common_queries": [
            "Total revenue by month",
            "Overdue invoices",
            "Average invoice amount",
            "Payment rate analysis",
            "Revenue by customer segment"
        ]
    },
    
    "payments": {
        "description": "Payment transactions for customer invoices including payment method and transaction details.",
        "columns": {
            "payment_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the payment",
                "is_pk": True
            },
            "invoice_id": {
                "type": "INTEGER",
                "description": "Foreign key to invoice",
                "fk": "invoices.invoice_id"
            },
            "customer_id": {
                "type": "INTEGER",
                "description": "Foreign key to customer",
                "fk": "customers.customer_id"
            },
            "payment_date": {
                "type": "TIMESTAMP",
                "description": "When payment was made"
            },
            "payment_amount": {
                "type": "REAL",
                "description": "Amount paid in USD"
            },
            "payment_method": {
                "type": "TEXT",
                "description": "Method of payment",
                "sample_values": ["credit_card", "debit_card", "bank_transfer", "auto_pay", "check"]
            },
            "transaction_id": {
                "type": "TEXT",
                "description": "Unique transaction reference"
            },
            "payment_status": {
                "type": "TEXT",
                "description": "Status of payment",
                "sample_values": ["completed", "pending", "failed", "refunded"]
            }
        },
        "relationships": [
            {"table": "invoices", "type": "many_to_one", "key": "invoice_id"},
            {"table": "customers", "type": "many_to_one", "key": "customer_id"}
        ],
        "common_queries": [
            "Payment method distribution",
            "Daily/monthly payment totals",
            "Failed payment analysis"
        ]
    },
    
    "billing_disputes": {
        "description": "Customer disputes about billing charges including dispute reason, amount, and resolution status.",
        "columns": {
            "dispute_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the dispute",
                "is_pk": True
            },
            "invoice_id": {
                "type": "INTEGER",
                "description": "Foreign key to disputed invoice",
                "fk": "invoices.invoice_id"
            },
            "customer_id": {
                "type": "INTEGER",
                "description": "Foreign key to customer",
                "fk": "customers.customer_id"
            },
            "dispute_date": {
                "type": "DATE",
                "description": "When dispute was filed"
            },
            "dispute_reason": {
                "type": "TEXT",
                "description": "Reason for the dispute",
                "sample_values": ["Incorrect charges", "Duplicate billing", "Service not received", "Unauthorized charges"]
            },
            "disputed_amount": {
                "type": "REAL",
                "description": "Amount being disputed in USD"
            },
            "resolution_status": {
                "type": "TEXT",
                "description": "Current status of dispute",
                "sample_values": ["open", "investigating", "resolved", "rejected"]
            },
            "resolution_date": {
                "type": "DATE",
                "description": "When dispute was resolved"
            },
            "resolution_notes": {
                "type": "TEXT",
                "description": "Notes about the resolution"
            }
        },
        "relationships": [
            {"table": "invoices", "type": "many_to_one", "key": "invoice_id"},
            {"table": "customers", "type": "many_to_one", "key": "customer_id"}
        ],
        "common_queries": [
            "Open disputes count",
            "Common dispute reasons",
            "Average dispute resolution time",
            "Total disputed amounts"
        ]
    },
    
    # =========================================
    # SUPPORT CATEGORY TABLES
    # =========================================
    
    "network_towers": {
        "description": "Cell tower infrastructure information including location, type, capacity, and operational status.",
        "columns": {
            "tower_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the tower",
                "is_pk": True
            },
            "tower_name": {
                "type": "TEXT",
                "description": "Identifier name for the tower"
            },
            "tower_type": {
                "type": "TEXT",
                "description": "Technology type",
                "sample_values": ["4G LTE", "5G", "3G", "Macro Cell", "Small Cell"]
            },
            "latitude": {
                "type": "REAL",
                "description": "Geographic latitude"
            },
            "longitude": {
                "type": "REAL",
                "description": "Geographic longitude"
            },
            "city": {
                "type": "TEXT",
                "description": "City where tower is located"
            },
            "state": {
                "type": "TEXT",
                "description": "State where tower is located"
            },
            "coverage_radius_km": {
                "type": "REAL",
                "description": "Coverage radius in kilometers"
            },
            "installation_date": {
                "type": "DATE",
                "description": "When tower was installed"
            },
            "status": {
                "type": "TEXT",
                "description": "Operational status",
                "sample_values": ["active", "maintenance", "offline"]
            },
            "capacity_users": {
                "type": "INTEGER",
                "description": "Maximum concurrent users supported"
            }
        },
        "relationships": [
            {"table": "service_outages", "type": "one_to_many", "key": "tower_id"}
        ],
        "common_queries": [
            "Towers by technology type",
            "Coverage analysis by region",
            "Towers under maintenance"
        ]
    },
    
    "service_outages": {
        "description": "Network outage incidents including affected area, duration, cause, and resolution.",
        "columns": {
            "outage_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the outage",
                "is_pk": True
            },
            "tower_id": {
                "type": "INTEGER",
                "description": "Foreign key to affected tower",
                "fk": "network_towers.tower_id"
            },
            "outage_type": {
                "type": "TEXT",
                "description": "Category of outage",
                "sample_values": ["planned_maintenance", "equipment_failure", "power_outage", "weather", "network_congestion"]
            },
            "affected_area": {
                "type": "TEXT",
                "description": "Geographic area affected"
            },
            "start_time": {
                "type": "TIMESTAMP",
                "description": "When outage started"
            },
            "end_time": {
                "type": "TIMESTAMP",
                "description": "When outage was resolved"
            },
            "affected_customers": {
                "type": "INTEGER",
                "description": "Estimated number of affected customers"
            },
            "cause": {
                "type": "TEXT",
                "description": "Root cause of the outage"
            },
            "resolution_notes": {
                "type": "TEXT",
                "description": "How the outage was resolved"
            }
        },
        "relationships": [
            {"table": "network_towers", "type": "many_to_one", "key": "tower_id"}
        ],
        "common_queries": [
            "Recent outages",
            "Average outage duration",
            "Most affected areas",
            "Outage frequency by type"
        ]
    },
    
    "support_tickets": {
        "description": "Customer support requests and issues including category, priority, status, and resolution details.",
        "columns": {
            "ticket_id": {
                "type": "INTEGER",
                "description": "Unique identifier for the ticket",
                "is_pk": True
            },
            "customer_id": {
                "type": "INTEGER",
                "description": "Foreign key to customer",
                "fk": "customers.customer_id"
            },
            "ticket_category": {
                "type": "TEXT",
                "description": "Category of the issue",
                "sample_values": ["billing", "technical", "account", "network", "device", "plan_change", "general"]
            },
            "ticket_priority": {
                "type": "TEXT",
                "description": "Priority level",
                "sample_values": ["low", "medium", "high", "urgent"]
            },
            "subject": {
                "type": "TEXT",
                "description": "Brief subject of the ticket"
            },
            "description": {
                "type": "TEXT",
                "description": "Detailed description of the issue"
            },
            "status": {
                "type": "TEXT",
                "description": "Current ticket status",
                "sample_values": ["open", "in_progress", "pending_customer", "resolved", "closed"]
            },
            "created_at": {
                "type": "TIMESTAMP",
                "description": "When ticket was created"
            },
            "resolved_at": {
                "type": "TIMESTAMP",
                "description": "When ticket was resolved"
            },
            "resolution_notes": {
                "type": "TEXT",
                "description": "Notes about the resolution"
            },
            "agent_id": {
                "type": "INTEGER",
                "description": "ID of support agent handling the ticket"
            },
            "satisfaction_rating": {
                "type": "INTEGER",
                "description": "Customer satisfaction rating (1-5)"
            }
        },
        "relationships": [
            {"table": "customers", "type": "many_to_one", "key": "customer_id"}
        ],
        "common_queries": [
            "Open ticket count",
            "Average resolution time",
            "Tickets by category",
            "Customer satisfaction scores",
            "Agent performance metrics"
        ]
    }
}


def get_metadata_for_tables(table_names: List[str]) -> Dict[str, Dict[str, Any]]:
    """
    Get metadata for specific tables.
    
    Args:
        table_names: List of table names to retrieve metadata for
        
    Returns:
        Dictionary of table metadata
    """
    result = {}
    for table_name in table_names:
        if table_name in TABLE_METADATA:
            result[table_name] = TABLE_METADATA[table_name]
    return result


def get_all_metadata() -> Dict[str, Dict[str, Any]]:
    """
    Get metadata for all tables.
    
    Returns:
        Complete table metadata dictionary
    """
    return TABLE_METADATA


def get_table_summary() -> str:
    """
    Get a summary of all tables for LLM context.
    
    Returns:
        Formatted string summarizing all tables
    """
    summary_lines = ["Available tables in the telecom database:\n"]
    
    for table_name, meta in TABLE_METADATA.items():
        columns = ", ".join(meta["columns"].keys())
        summary_lines.append(f"- {table_name}: {meta['description']}")
        summary_lines.append(f"  Columns: {columns}\n")
    
    return "\n".join(summary_lines)


def get_schema_for_prompt() -> str:
    """
    Generate a schema description suitable for LLM prompts.
    
    Returns:
        Formatted schema string for LLM context
    """
    schema_parts = []
    
    for table_name, meta in TABLE_METADATA.items():
        columns_desc = []
        for col_name, col_info in meta["columns"].items():
            col_type = col_info["type"]
            col_desc = col_info["description"]
            pk_marker = " (PK)" if col_info.get("is_pk") else ""
            fk_marker = f" -> {col_info['fk']}" if col_info.get("fk") else ""
            columns_desc.append(f"    {col_name} {col_type}{pk_marker}{fk_marker} -- {col_desc}")
        
        table_schema = f"""
TABLE: {table_name}
Description: {meta['description']}
Columns:
{chr(10).join(columns_desc)}
"""
        schema_parts.append(table_schema)
    
    return "\n".join(schema_parts)
