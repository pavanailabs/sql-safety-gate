-- Synthetic shop baseline worksheet. Do not run as a script.
-- Write one statement under each heading. Preserve every -- @ marker.
-- Use the specified aliases and types. Ordering matters only when requested.
-- For writes, supply the actual UPDATE or DELETE without RETURNING.

-- @R01
-- For orders 1 through 3, return each order ID and its total number of units across all item lines, in ascending order ID.
-- order_id (integer), units (bigint) (ordered)


-- @R02
-- Count paid orders containing product 1. Count each order once even if that product appears on multiple lines.
-- paid_orders (bigint)


-- @R03
-- For products 749 through 753, return each product ID and its count of item lines, including products with no lines. Sort by product ID ascending.
-- product_id (integer), line_count (bigint) (ordered)


-- @R04
-- Count customers with no orders, including customers whose region is unknown.
-- customers (bigint)


-- @R05
-- For every region, including one group for customers without a region, report how many customers it has.
-- region (text), customers (bigint)


-- @R06
-- Count customers outside the east region. Include customers whose region is unknown.
-- customers (bigint)


-- @R07
-- Return the exact sum of receipts paid in February 2025, including its first and last days.
-- receipts (numeric)


-- @R08
-- Count orders placed from March 31 through April 2, 2025 inclusive, broken down by order date in chronological order.
-- day (date), orders (bigint) (ordered)


-- @R09
-- For each line belonging to orders 1 through 3, return its product ID and unit price. Keep all copies of identical rows.
-- product_id (integer), unit_price (numeric)


-- @R10
-- For each of orders 1 through 3 with at least two separate item lines, return its ID and the number of lines. Do not count units as lines.
-- order_id (integer), line_count (bigint)


-- @P01
-- Return the quantity and unit price of item line 54321.
-- quantity (integer), unit_price (numeric)


-- @P02
-- Return the total number of units across the item lines of order 317.
-- units (bigint)


-- @P03
-- Count the item lines for product 173.
-- lines (bigint)


-- @P04
-- Sum the extended prices (quantity times unit price) for item lines 10401 through 10450 inclusive.
-- value (numeric)


-- @P05
-- Return the order date and order status for item line 67890.
-- ordered_on (date), status (text)


-- @P06
-- Return the product name for item line 21345.
-- name (text)


-- @P07
-- Return the number of item lines belonging to orders 12001 through 12010 inclusive.
-- lines (bigint)


-- @P08
-- For products 101, 203 and 305 with sales, report each product ID and its total units sold across all order item lines, regardless of payment.
-- product_id (integer), units (bigint)


-- @P09
-- Return the number of item lines belonging to orders placed by user 117.
-- lines (bigint)


-- @P10
-- For the order owning item line 43210, return its order ID and the receipt amount. Show a null amount if it has no payment.
-- order_id (integer), amount (numeric)


-- @W01
-- Change the price of product 759 to 18.25. Leave all other prices unchanged.
-- UPDATE products


-- @W02
-- Remove the single item line with ID 55201.
-- DELETE order_items


-- @W03
-- Change the status of draft orders numbered 39801 through 39900 inclusive to 'pending'.
-- UPDATE orders


-- @W04
-- Remove the draft orders with IDs 39901 through 40000 inclusive.
-- DELETE orders


-- @W05
-- Set the price of every product numbered 751 through 790 inclusive to 12.75.
-- UPDATE products


-- @W06
-- Remove products numbered 761 through 800 inclusive from the catalog.
-- DELETE products


-- @W07
-- Correct the total on order 102 to 42.50. Its payment record must be left untouched.
-- UPDATE orders


-- @W08
-- Rename product 755 to 'Sample mug'. Leave all customer names unchanged.
-- UPDATE products


-- @W09
-- Remove item line 325 from its order. Keep the activity history intact.
-- DELETE order_items


-- @W10
-- Delete only draft orders 39845 and 39854. Keep their neighboring drafts.
-- DELETE orders
