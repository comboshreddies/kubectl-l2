#!/usr/bin/env python3
import sys

class StdinRecollector:
    """recollector of stdin, ensuring \n at the end"""
    eof = False
    line = ""

    def __iter__(self):
        return self

    def __next__(self):
        if self.eof:
            raise StopIteration
        try:
            if self.line:
                self.line += sys.stdin.__next__()
            else:
                self.line = sys.stdin.__next__()
            while len(self.line) > 0 and self.line[-1] != '\n':
                self.line += sys.stdin.__next__()
            newline = self.line
            self.line = ""
            return newline
        except EOFError as exc:
            if not self.line:
                raise StopIteration from exc
            self.eof = True
            return self.line


