# Kyle Sullivan
# Dr. Weinberger
# PA3 - CPSC408
# 2454508

import sys
from lark import Lark, Transformer, Tree
import lark
import os
sys.setrecursionlimit(100000)

#print(f"Python version: {sys.version}")
#print(f"Lark version: {lark.__version__}")

def interpret(source_code):
    cst = parser.parse(source_code)
    ast = LambdaCalculusTransformer().transform(cst)
    if ast[0] == 'seq':
        return " ;; ".join(linearize(evaluate(e)) for e in ast[1:])
    result_ast = evaluate(ast)
    result = linearize(result_ast)
    return result

# convert concrete syntax to CST
parser = Lark(open("grammar.lark").read(), parser='lalr')

# convert CST to AST
class LambdaCalculusTransformer(Transformer):
    def __default__(self, data, children, meta):
        return (str(data), *children)

    def num(self, args):
        token, = args
        return ('num', float(token))

    def let(self, args):
        name, e1, e2 = args
        return ('app', ('lam', name, e2), e1)

    def letrec(self, args):
        name, e1, e2 = args
        return self.let([name, ('fix', ('lam', name, e1)), e2])

    def NAME(self, token):
        return str(token)

BINARY_OPS = {
    'plus':  lambda a, b: a + b,
    'minus': lambda a, b: a - b,
    'times': lambda a, b: a * b,
    'leq':   lambda a, b: float(a <= b),
}

OP_SYMBOLS = {'plus': '+', 'minus': '-', 'times': '*', 'leq': '<='}

# reduce AST to normal form
def evaluate(tree):
    if tree[0] == 'app':
        e1 = evaluate(tree[1])
        if e1[0] == 'lam':
            body = e1[2]
            name = e1[1]
            arg = tree[2]
            rhs = substitute(body, name, arg)
            result = evaluate(rhs)
            pass
        else:
            result = ('app', e1, tree[2])
            pass
    elif tree[0] in BINARY_OPS:
        e1 = evaluate(tree[1])
        e2 = evaluate(tree[2])
        if e1[0] == 'num' and e2[0] == 'num':
            result = ('num', BINARY_OPS[tree[0]](e1[1], e2[1]))
        else:
            result = (tree[0], e1, e2)
    elif tree[0] == 'neg':
        e = evaluate(tree[1])
        if e[0] == 'num':
            result = ('num', -e[1])
        else:
            result = ('neg', e)
    elif tree[0] == 'eq':
        result = ('num', float(evaluate(tree[1]) == evaluate(tree[2])))
    elif tree[0] == 'if':
        c = evaluate(tree[1])
        if c[0] == 'num':
            result = evaluate(tree[2] if c[1] else tree[3])
        else:
            result = ('if', c, tree[2], tree[3])
    elif tree[0] == 'fix':
        result = evaluate(('app', tree[1], tree))
    elif tree[0] == 'cons':
        result = ('cons', evaluate(tree[1]), evaluate(tree[2]))
    elif tree[0] in ('hd', 'tl'):
        e = evaluate(tree[1])
        if e[0] == 'cons':
            result = e[1] if tree[0] == 'hd' else e[2]
        else:
            result = (tree[0], e)
    else:
        result = tree
        pass
    return result

# generate a fresh name 
class NameGenerator:
    def __init__(self):
        self.counter = 0

    def generate(self):
        self.counter += 1
        return 'Var' + str(self.counter)

name_generator = NameGenerator()

# for beta reduction (capture-avoiding substitution)
def substitute(tree, name, replacement):
    if tree[0] == 'var':
        if tree[1] == name:
            return replacement
        else:
            return tree
    elif tree[0] == 'lam':
        if tree[1] == name:
            return tree
        else:
            fresh_name = name_generator.generate()
            return ('lam', fresh_name, substitute(substitute(tree[2], tree[1], ('var', fresh_name)), name, replacement))
    else:
        return (tree[0], *[substitute(c, name, replacement) if isinstance(c, tuple) else c for c in tree[1:]])

def linearize(ast):
    if ast[0] == 'var':
        return ast[1]
    elif ast[0] == 'lam':
        return "(" + "\\" + ast[1] + "." + linearize(ast[2]) + ")"
    elif ast[0] == 'app':
        return "(" + linearize(ast[1]) + " " + linearize(ast[2]) + ")"
    elif ast[0] == 'num':
        return str(ast[1])
    elif ast[0] in BINARY_OPS:
        return "(" + linearize(ast[1]) + " " + OP_SYMBOLS[ast[0]] + " " + linearize(ast[2]) + ")"
    elif ast[0] == 'neg':
        return "-" + linearize(ast[1])
    elif ast[0] == 'cons':
        return "(" + linearize(ast[1]) + " : " + linearize(ast[2]) + ")"
    elif ast[0] == 'nil':
        return "#"
    else:
        return "(" + " ".join([ast[0]] + [linearize(c) for c in ast[1:]]) + ")"

def main():
    import sys
    if len(sys.argv) != 2:
        #print("Usage: python interpreter.py <filename or expression>", file=sys.stderr)
        sys.exit(1)

    input_arg = sys.argv[1]

    if os.path.isfile(input_arg):
        # If the input is a valid file path, read from the file
        with open(input_arg, 'r') as file:
            expression = file.read()
    else:
        # Otherwise, treat the input as a direct expression
        expression = input_arg

    result = interpret(expression)
    print(result)

if __name__ == "__main__":
    main()
