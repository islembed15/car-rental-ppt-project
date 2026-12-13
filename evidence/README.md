# Evidence for "Testing and Demonstration"

| File | Shows |
|------|-------|
| `pytest-output.txt` | `pytest -v`: all tests passing, including `test_garages.py` |
| `flake8-output.txt` | `flake8 .` with no warnings |
| `cli-session.txt` | CLI session: CSV import (with the rejected rows of `cars_bad.csv`), a one-way rental Berlin → München, a rental planned to the full Frankfurt Flughafen garage and changed to Hamburg at return (2 days late), and the report |

Still to capture by hand (screenshots of the web UI):

- [ ] Rent dialog showing a one-way fee in the quote
- [ ] Fleet page showing the car in its new garage after a one-way return
- [ ] Return dialog: changing the return garage (full garages are disabled)
- [ ] Toast for pickup from the wrong garage (400) and returning to a full garage (409)
- [ ] Toasts for renting an unavailable car (409), invalid dates (400), unknown id (404)
- [ ] Exported CSV opened in a spreadsheet; import of `cars_bad.csv` showing rejected rows
- [ ] Reports page with cars per garage and one-way statistics
