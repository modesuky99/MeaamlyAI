def add(a, b):
    """Add two numbers"""
    return a + b

def multiply(a, b):
    return a * b

class Calculator:
    def __init__(self):
        self.result = 0
    def add(self, x):
        self.result += x
        return self.result