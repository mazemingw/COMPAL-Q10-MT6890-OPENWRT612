"""Encode a single, uncompressed UCS2 SMS-SUBMIT. Never sends by itself."""
import re

def encode(number: str, text: str) -> str:
    if not re.fullmatch(r'\+[1-9][0-9]{3,14}', number):
        raise ValueError('Use an international +country-code number')
    if not text or any(ord(c) > 0xffff for c in text):
        raise ValueError('Use nonempty UCS2 text without supplementary characters')
    data = text.encode('utf-16-be')
    if len(data) > 140:
        raise ValueError('This sender supports one SMS, at most 70 UCS2 characters')
    digits = number[1:]
    padded = digits + ('F' if len(digits) % 2 else '')
    address = bytes.fromhex(''.join(padded[i+1]+padded[i] for i in range(0,len(padded),2)))
    return (bytes([0,1,0,len(digits),0x91])+address+bytes([0,8,len(data)])+data).hex().upper()

if __name__ == '__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('number');p.add_argument('text')
    a=p.parse_args();print(encode(a.number,a.text))
