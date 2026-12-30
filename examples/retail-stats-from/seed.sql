-- The generated schema seeds group 1 and the channel and status dictionaries.
INSERT INTO sales_region_data (id, retail_group, region_code, name, create_time, update_time, version)
VALUES (1, 1, 'EAST', 'East', 0, 0, 1);

INSERT INTO retail_store_data (id, sales_region, store_code, name, floor_sqm, create_time, update_time, version)
VALUES (1, 1, 'E1', 'East One', 800, 0, 0, 1),
       (2, 1, 'E2', 'East Two', 900, 0, 0, 1),
       (3, 1, 'E3', 'East Three', 700, 0, 0, 1);

INSERT INTO member_account_data (id, retail_group, member_code, create_time, update_time, version)
VALUES (1, 1, 'A', 0, 0, 1), (2, 1, 'B', 0, 0, 1);

INSERT INTO sales_order_data (id, retail_store, member_account, sales_channel, order_status,
    order_number, business_date, currency_code, total_minor, cost_minor, create_time, update_time, version)
VALUES (1, 1, 1, 1001, 1003, 'SO-01', '2026-10-02', 'CNY', 20000, 12000, 0, 0, 1),
       (2, 1, 1, 1001, 1001, 'SO-02', '2026-10-02', 'CNY', 10000,  6000, 0, 0, 1),
       (3, 2, 2, 1001, 1003, 'SO-03', '2026-10-03', 'CNY', 30000, 18000, 0, 0, 1),
       (4, 2, 1, 1002, 1003, 'SO-04', '2026-10-04', 'CNY', 90000, 54000, 0, 0, 1),
       (5, 1, 1, 1001, 1003, 'SO-05', '2026-11-01', 'CNY', 50000, 30000, 0, 0, 1),
       (6, 2, 1, 1001, 1003, 'SO-06', '2026-10-04', 'USD', 70000, 42000, 0, 0, 1);
