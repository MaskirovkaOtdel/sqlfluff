SELECT TYPEOF What WHEN Account THEN Phone ELSE Name END FROM Task;

SELECT
    TYPEOF What
        WHEN Account THEN Phone
        WHEN Opportunity THEN Amount
        ELSE Name
    END
FROM Task;
