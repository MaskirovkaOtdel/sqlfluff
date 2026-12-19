CREATE CATALOG memory USING memory;

CREATE CATALOG IF NOT EXISTS memory USING memory;

CREATE CATALOG tpch USING tpch WITH (splits_per_node = 4);

CREATE CATALOG c USING postgresql
WITH (connection_url = 'jdbc:postgresql://example.net:5432/users');

CREATE CATALOG hive USING hive
WITH (
    "hive.metastore.uri" = 'thrift://example.net:9083',
    hive.recursive_directories = 'true'
);
