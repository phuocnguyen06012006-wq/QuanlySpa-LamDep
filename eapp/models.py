from datetime import date, datetime, time, timedelta
from decimal import Decimal
import hashlib
from flask_login import UserMixin
from sqlalchemy import (
    CheckConstraint, Column, Date, DateTime, ForeignKey,
    Index, Integer, Numeric, String, Text, Time
)
from sqlalchemy.orm import relationship
from eapp import app, db

#ham bam mat khau
def bam_mat_khau(mat_khau):
    return str(hashlib.md5(mat_khau.strip().encode('utf-8')).hexdigest())
