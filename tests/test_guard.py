from ekpi import guard

DOC = "Total invoiced revenue for October: USD 48,250. The target remains USD 60,000 per month."


def test_accepts_verbatim_quote_with_the_value():
    assert guard.is_grounded(48250, "Total invoiced revenue for October: USD 48,250", DOC)


def test_ignores_case_accents_and_whitespace():
    assert guard.quote_in_document("TOTAL   invoiced revenue", DOC)
    assert guard.quote_in_document("Educación", "La educación es clave")


def test_rejects_a_number_that_is_not_in_the_quote():
    assert not guard.is_grounded(50000, "Total invoiced revenue for October: USD 48,250", DOC)


def test_rejects_a_quote_that_is_not_in_the_document():
    assert not guard.is_grounded(48250, "Revenue reached USD 48,250 thanks to sponsors", DOC)


def test_rejects_empty_quote():
    assert not guard.is_grounded(48250, "", DOC)


def test_decimal_values():
    assert guard.is_grounded(7.5, "average watch time was 7.5 minutes", "The average watch time was 7.5 minutes.")


def test_find_span_points_to_the_exact_characters():
    quote = "USD 48,250"
    start, end = guard.find_span(quote, DOC)
    assert DOC[start:end] == quote
