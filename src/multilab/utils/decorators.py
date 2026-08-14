import functools


def retry(max_retries=5):
    """Retry a function a number of times before raising an exception.
    :param max_retries: 5 by default.
    :return: retried function."""
    def decorator(func):

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            retries = 0
            while retries < max_retries:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    retries += 1
                    print(f"Attempt {retries} of {max_retries}. Error: {e}")
            raise Exception(f"Failed after {max_retries} attempts.")

        return wrapper

    return decorator


def error(message):
    """Decorator that catches exceptions and prints an error message.
    :param message: as the error message.
    :return: decorated function."""
    def decorator(func):

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                func(*args, **kwargs)
            except Exception as e:
                print(message, e)

        return wrapper

    return decorator
