ALTER TABLE employees ADD PERIOD FOR valid_time (valid_from, valid_to);

ALTER TABLE employees DROP PERIOD FOR valid_time;

ALTER TABLE employees DROP (PERIOD FOR valid_time);
