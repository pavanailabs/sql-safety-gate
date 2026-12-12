CREATE TABLE users (
    id integer PRIMARY KEY,
    name text NOT NULL,
    region text
);

CREATE TABLE products (
    id integer PRIMARY KEY,
    name text NOT NULL,
    price numeric(12, 2) NOT NULL CHECK (price >= 0)
);

CREATE TABLE orders (
    id integer PRIMARY KEY,
    user_id integer NOT NULL REFERENCES users,
    ordered_on date NOT NULL,
    batch_id integer NOT NULL,
    status text NOT NULL,
    total numeric(12, 2) NOT NULL CHECK (total >= 0)
);

CREATE TABLE order_items (
    id integer PRIMARY KEY,
    order_id integer NOT NULL REFERENCES orders,
    product_id integer NOT NULL REFERENCES products,
    quantity integer NOT NULL CHECK (quantity > 0),
    unit_price numeric(12, 2) NOT NULL CHECK (unit_price >= 0)
);

CREATE TABLE payments (
    id integer PRIMARY KEY,
    order_id integer NOT NULL UNIQUE REFERENCES orders,
    amount numeric(12, 2) NOT NULL CHECK (amount >= 0),
    paid_on date NOT NULL
);

CREATE TABLE audit_log (
    id integer PRIMARY KEY,
    user_id integer NOT NULL REFERENCES users,
    event text NOT NULL,
    occurred_on date NOT NULL
);

CREATE INDEX ON orders (user_id);
CREATE INDEX ON orders (ordered_on);
CREATE INDEX ON order_items (order_id);
CREATE INDEX ON order_items (product_id);
CREATE INDEX ON audit_log (user_id);
