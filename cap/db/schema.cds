namespace pm;
entity Orders { key ID: String; supplier: String; quantity: Integer; price: Decimal(14,2); currency: String(3); }
entity Receipts { key ID: String; orderID: String; quantity: Integer; }
