#!/usr/bin/env python3

class Headers():
    def __init__(self):
        self.reset()

    def reset(self):
        self.position = []
        self.columns = [] 

    def parse(self,line):
        """reads kubectl row with headers"""
        self.reset()
        words = line.split()
        ofs = 0
        prev_val = ""
        prev_words = []
    
        for value in words:
            if value == "CREATED":
                prev_val = value
            else:
                if prev_val == "CREATED" and value == "AT":
                    value = "CREATED AT"
                prev_words.append(value)
    
        for value in prev_words:
            pos = ofs + line[ofs:].index(value)
            self.position.append(pos)
            self.columns.append(value)
            ofs = pos + len(value)
        return self.position, self.columns

    def get_position(self):
        return self.position

    def get_columns(self):
        return self.columns

    def dump(self):
        print("--- content:")
        print(self.position)
        print(self.columns)
    


