"""Django project initialization with PyMySQL compatibility for MySQL/MariaDB."""

import pymysql

pymysql.install_as_MySQLdb()
