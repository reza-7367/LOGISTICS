"""Django admin registrations for the Logistics app.

Subpackage admin modules are not auto-discovered by Django, so import them here.
"""
from logistics.operations import admin as operations_admin  # noqa: F401
