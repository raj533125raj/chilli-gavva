"""A test class that borrows the setup of another one does not play the other one's tests a second time.

    @only_own_tests
    class Mine(Other): ...

Only for a class that changes nothing the borrowed tests use; else the second run checks something new and must stay.
"""


def only_own_tests(cls):
    for name in dir(cls):
        if name.startswith('test') and name not in vars(cls):
            setattr(cls, name, None)
    return cls
