#!/usr/bin/env python3

class Content():
    def __init__(self):
        self.line = ""
        self.content = {}

    def read_row_from_line(self,position, columns, line):
        """reads content of kubectl output after header"""
        self.line = line
        if len(position):
            for idx, value in enumerate(position):
                if idx + 1 < len(position):
                    item = line[value: position[idx + 1] - 1]
                else:
                    item = line[value: -1]
                self.content[columns[idx]] = item.rstrip()
        return self.content

    def get_all(self):
        return self.content

    def get(self,key):
        if key in self.content:
            return self.content[key]
        return False
  
    def get_line(self):
        return self.line
 
    def dump(self):
        print("-- content:")
        print(self.content) 

