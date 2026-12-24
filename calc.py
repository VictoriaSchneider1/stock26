"""Если добавлен student.py, он имеет приоритет при проверке на сервере."""
from importlib.util import find_spec
if find_spec('student'):
    from student import solve
    mode="Авторский модуль"
else:
    from static.reference import solve
    mode="Учебный эталон ИИ"
