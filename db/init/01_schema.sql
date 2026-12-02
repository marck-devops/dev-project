CREATE TABLE products (
    id          SERIAL PRIMARY KEY,
    sku         VARCHAR(32)   NOT NULL UNIQUE,
    name        VARCHAR(120)  NOT NULL,
    price       NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    stock       INTEGER       NOT NULL DEFAULT 0 CHECK (stock >= 0),
    created_at  TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TYPE order_status AS ENUM ('pending', 'processing', 'shipped', 'delivered', 'cancelled');

CREATE TABLE orders (
    id              SERIAL PRIMARY KEY,
    customer_name   VARCHAR(120)  NOT NULL,
    customer_email  VARCHAR(254)  NOT NULL,
    status          order_status  NOT NULL DEFAULT 'pending',
    total           NUMERIC(12,2) NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ   NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE order_items (
    id          SERIAL PRIMARY KEY,
    order_id    INTEGER       NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id  INTEGER       NOT NULL REFERENCES products(id),
    quantity    INTEGER       NOT NULL CHECK (quantity > 0),
    unit_price  NUMERIC(10,2) NOT NULL   -- price at time of order
);

CREATE INDEX idx_order_items_order ON order_items(order_id);
CREATE INDEX idx_orders_status     ON orders(status);
