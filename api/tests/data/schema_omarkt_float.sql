-- Schemat som API:t skapar med create_all() med modellerna vid 5e4e1a0 (issue #17), utläst ur MariaDB med
-- SHOW CREATE TABLE: alla kolumner finns, km-kolumnerna är FLOAT och det finns ingen alembic_version.
-- Så ser en databas i drift ut före uppgraderingen. Fryst: uppdatera den inte när modellerna ändras.
-- En sats per semikolon i radslutet.

CREATE TABLE places (
  id int(11) NOT NULL AUTO_INCREMENT,
  address text DEFAULT NULL,
  lat float DEFAULT NULL,
  lon float DEFAULT NULL,
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE settings (
  id int(11) NOT NULL AUTO_INCREMENT,
  `key` varchar(190) NOT NULL,
  value text DEFAULT NULL,
  updated_at datetime NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY `key` (`key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE users (
  id int(11) NOT NULL AUTO_INCREMENT,
  username varchar(190) NOT NULL,
  password_hash varchar(190) NOT NULL,
  is_admin tinyint(1) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE vehicles (
  id int(11) NOT NULL AUTO_INCREMENT,
  reg_no varchar(32) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY ix_vehicles_reg_no (reg_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE api_tokens (
  id int(11) NOT NULL AUTO_INCREMENT,
  user_id int(11) NOT NULL,
  name varchar(100) NOT NULL,
  token_hash varchar(255) NOT NULL,
  scope varchar(100) NOT NULL,
  created_at datetime NOT NULL,
  expires_at datetime DEFAULT NULL,
  revoked tinyint(1) NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY token_hash (token_hash),
  KEY ix_api_tokens_user_id (user_id),
  KEY ix_api_tokens_id (id),
  CONSTRAINT api_tokens_ibfk_1 FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE ha_settings (
  id int(11) NOT NULL AUTO_INCREMENT,
  user_id int(11) NOT NULL,
  base_url text DEFAULT NULL,
  token text DEFAULT NULL,
  odometer_entity varchar(255) DEFAULT NULL,
  vehicle_reg varchar(64) DEFAULT NULL,
  force_domain varchar(255) DEFAULT NULL,
  force_service varchar(255) DEFAULT NULL,
  force_data_json text DEFAULT NULL,
  updated_at datetime NOT NULL,
  PRIMARY KEY (id),
  KEY ix_ha_settings_user_id (user_id),
  CONSTRAINT ha_settings_ibfk_1 FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE odometer_snapshots (
  id int(11) NOT NULL AUTO_INCREMENT,
  vehicle_id int(11) NOT NULL,
  at datetime NOT NULL,
  value_km float NOT NULL,
  PRIMARY KEY (id),
  KEY ix_odometer_snapshots_vehicle_id (vehicle_id),
  CONSTRAINT odometer_snapshots_ibfk_1 FOREIGN KEY (vehicle_id) REFERENCES vehicles (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE trip_templates (
  id int(11) NOT NULL AUTO_INCREMENT,
  user_id int(11) NOT NULL,
  name varchar(190) NOT NULL,
  default_purpose text DEFAULT NULL,
  business tinyint(1) NOT NULL,
  default_distance_km float DEFAULT NULL,
  default_vehicle_reg varchar(64) DEFAULT NULL,
  default_driver_name varchar(190) DEFAULT NULL,
  default_start_address text DEFAULT NULL,
  default_end_address text DEFAULT NULL,
  created_at datetime NOT NULL,
  updated_at datetime NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_template_user_name (user_id, name),
  KEY ix_trip_templates_user_id (user_id),
  CONSTRAINT trip_templates_ibfk_1 FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE trips (
  id int(11) NOT NULL AUTO_INCREMENT,
  user_id int(11) NOT NULL,
  vehicle_id int(11) NOT NULL,
  started_at datetime NOT NULL,
  ended_at datetime DEFAULT NULL,
  start_place_id int(11) DEFAULT NULL,
  end_place_id int(11) DEFAULT NULL,
  start_odometer_km float DEFAULT NULL,
  end_odometer_km float DEFAULT NULL,
  distance_km float DEFAULT NULL,
  purpose text DEFAULT NULL,
  business tinyint(1) NOT NULL,
  driver_name varchar(190) DEFAULT NULL,
  start_address text DEFAULT NULL,
  end_address text DEFAULT NULL,
  created_at datetime NOT NULL,
  updated_at datetime NOT NULL,
  PRIMARY KEY (id),
  KEY start_place_id (start_place_id),
  KEY end_place_id (end_place_id),
  KEY ix_trips_vehicle_id (vehicle_id),
  KEY ix_trips_user_vehicle_started (user_id, vehicle_id, started_at),
  KEY ix_trips_user_id (user_id),
  CONSTRAINT trips_ibfk_1 FOREIGN KEY (user_id) REFERENCES users (id),
  CONSTRAINT trips_ibfk_2 FOREIGN KEY (vehicle_id) REFERENCES vehicles (id),
  CONSTRAINT trips_ibfk_3 FOREIGN KEY (start_place_id) REFERENCES places (id),
  CONSTRAINT trips_ibfk_4 FOREIGN KEY (end_place_id) REFERENCES places (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Data. Lösenordet är Gammalt-losen-1 (bcrypt, som då).
INSERT INTO users (id, username, password_hash, is_admin) VALUES
  (1, 'gammal', '$2b$12$SB3WlGITlguegqM1pkkc2udXlHnhtz0ET1jXuIyqANPRm06BgPYWq', 0);

INSERT INTO vehicles (id, reg_no) VALUES (1, 'ÅÄÖ123');

INSERT INTO trips (id, user_id, vehicle_id, started_at, ended_at, start_odometer_km, end_odometer_km,
                   distance_km, purpose, business, driver_name, start_address, end_address, created_at, updated_at) VALUES
  (1, 1, 1, '2025-03-01 08:00:00', '2025-03-01 09:00:00', 1000, 1012.5,
   12.5, 'Överlämning i Växjö', 1, 'Åsa Öberg', 'Ängsgatan 1', 'Örnvägen 2', '2025-03-01 09:00:00', '2025-03-01 09:00:00');

INSERT INTO ha_settings (id, user_id, base_url, token, odometer_entity, updated_at) VALUES
  (1, 1, 'http://127.0.0.1:1', 'gammal-token', 'sensor.matarstallning', '2025-03-01 09:00:00');
