from datetime import datetime, timedelta


def get_now(days=0):
    return datetime.now() + timedelta(days=days)


def datetime_to_date_str(my_time):
    return my_time.strftime("%d.%m.%Y")