#!/usr/bin/env bash
# Spike: går en databas skapad av dagens API (FLOAT, ingen versionsmärkning) att uppgradera med
# "alembic upgrade head" i en API-image som har migrationerna? uppgradering.sh <api-dir före> <api-dir efter>
set -euo pipefail
P=korjournal-issue17-spike; URL="mysql+pymysql://root:t@$P-db:3306/k?charset=utf8mb4"
trap 'docker stop $P-db $P-pg $P-api >/dev/null 2>&1 || true; docker network rm $P >/dev/null 2>&1 || true' EXIT
docker build -q -t $P:fore "$1" >/dev/null; docker build -q -t $P:efter "$2" >/dev/null
docker network create $P >/dev/null
docker run -d --rm --name $P-db --network $P --memory 1g --tmpfs /var/lib/mysql -e MARIADB_ROOT_PASSWORD=t -e MARIADB_DATABASE=k mariadb:11 >/dev/null
docker run -d --rm --name $P-pg --network $P --memory 1g --tmpfs /var/lib/postgresql/data -e POSTGRES_PASSWORD=t postgres:16-alpine >/dev/null
for _ in $(seq 60); do timeout 5 docker exec $P-db healthcheck.sh --connect --innodb_initialized >/dev/null 2>&1 && break; sleep 1; done
sql() { docker exec -i $P-db mariadb -uroot -pt -t "${1:-k}"; }
skapa='from app.db import engine; from app.models import Base; Base.metadata.create_all(engine)'
kor() { docker run --rm --name $P-kor --network $P --memory 1g -e DATABASE_URL="$1" "${@:2}"; }
upp() { kor "$1" $P:efter alembic upgrade head 2>&1; }
typer="select table_name,column_name,column_type,is_nullable from information_schema.columns where table_schema=database() and column_name like '%km'; select * from alembic_version; select id,start_odometer_km,end_odometer_km,distance_km from trips;"

echo "== dagens schema utan versionsmärkning"
kor "$URL" $P:fore python -c "$skapa"
sql <<<"insert into users(id,username,password_hash,is_admin) values(1,'a','x',1); insert into vehicles values(1,'ABC123');
insert into trips(user_id,vehicle_id,started_at,start_odometer_km,end_odometer_km,distance_km,business,created_at,updated_at)
select 1,1,now(),a,b,c,1,now(),now() from (select 0 a,12.2 b,12.2 c union all select 45678.9,99999.9,NULL union all select 123456.7,123468.9,11.9 union all select 200000.3,700000.1,12345.67 union all select 1024.125,12345.25,12.5) x;
select id,start_odometer_km,end_odometer_km,distance_km from trips;"
docker exec $P-db mariadb-dump -uroot -pt k > /tmp/$P.sql; grep -o "INSERT INTO .trips.*" -A5 /tmp/$P.sql | cut -c1-90
upp "$URL"; sql <<<"$typer"
echo "== andra gången"; upp "$URL"
echo "== avbruten: trips halvvägs (DECIMAL), ingen märkning"
sql <<<"create database d; create database a"
sql a < /tmp/$P.sql
sql a <<<"update trips set start_odometer_km=123456.7,end_odometer_km=123468.9 where id=3; alter table trips modify start_odometer_km decimal(65,12), modify end_odometer_km decimal(65,12), modify distance_km decimal(65,12)"
upp "${URL/\/k?//a?}"; sql a <<<"$typer"
echo "== återläst dump, sedan uppgradering"; sql d < /tmp/$P.sql; upp "${URL/\/k?//d?}"; sql d <<<"$typer"; rm /tmp/$P.sql
echo "== tom databas"; sql <<<"create database t"; upp "${URL/\/k?//t?}"
echo "== PostgreSQL"; PG="postgresql+psycopg2://postgres:t@$P-pg:5432/postgres"
kor "$PG" $P:fore python -c "$skapa"; upp "$PG"
docker exec $P-pg psql -U postgres -tc "select column_name,data_type from information_schema.columns where column_name like '%km'"
echo "== SQLite"; docker run --rm --name $P-kor $P:efter sh -c "python -c '$skapa'; alembic upgrade head; alembic upgrade head"
echo KLAR
