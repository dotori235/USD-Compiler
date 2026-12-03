class CompileError(Exception):
    def __init__(self, code, file, line, col, message):
        self.code, self.file, self.line, self.col, self.message = code, file, line, col, message
        super().__init__(f'{file}:{line}:{col}: error[{code}]: {message}')
