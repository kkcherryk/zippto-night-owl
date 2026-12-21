-- Issue 2: one city written 13 ways. Map every variant to a canonical name.
create or replace table ref_city_map as
select * from (values
  ('Bengaluru','Bengaluru'), ('bengaluru','Bengaluru'), ('Bangalore','Bengaluru'), ('BLR','Bengaluru'),
  ('Mumbai','Mumbai'),       ('mumbai','Mumbai'),       ('Bombay','Mumbai'),
  ('Gurugram','Gurugram'),   ('gurugram','Gurugram'),   ('Gurgaon','Gurugram'),
  ('Hyderabad','Hyderabad'), ('hyderabad','Hyderabad'), ('Hyd','Hyderabad')
) t(raw_city, city);
