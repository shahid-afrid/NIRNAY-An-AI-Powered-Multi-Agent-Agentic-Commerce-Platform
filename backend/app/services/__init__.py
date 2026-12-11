"""Application services hold business rules and own transactions.

Routes call services; services call repositories; repositories call the database.
Services raise `app.core.errors.AppError` subclasses, never HTTP exceptions.
"""
