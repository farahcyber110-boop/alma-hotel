# Jordan writes prices with a decimal point. Django's Arabic default is a comma, which made
# 85.000 JOD read as "85,000" in the admin.
DECIMAL_SEPARATOR = "."
THOUSAND_SEPARATOR = ","
