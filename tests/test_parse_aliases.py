import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from parse_netlist import parse_aliases


class AliasTests(unittest.TestCase):
    def test_escaped_uart_bus(self):
        text = 'wire [1:0] a;\nwire [1:0] \\rx.data ;\nassign a = \\rx.data ;'
        self.assertEqual(parse_aliases(text), [
            ('a[1]', '\\rx.data [1]'), ('a[0]', '\\rx.data [0]')])

    def test_ascending_bus_uses_declared_order(self):
        text = 'wire [0:2] a;\nwire [2:0] b;\nassign a = b;'
        self.assertEqual(parse_aliases(text), [
            ('a[0]', 'b[2]'), ('a[1]', 'b[1]'), ('a[2]', 'b[0]')])

    def test_concatenation(self):
        text = 'wire [1:0] a;\nwire x;\nwire y;\nassign a = {x, y};'
        self.assertEqual(parse_aliases(text), [('a[1]', 'x'), ('a[0]', 'y')])

    def test_slice(self):
        text = 'wire [1:0] a;\nwire [3:0] b;\nassign a = b[2:1];'
        self.assertEqual(parse_aliases(text), [('a[1]', 'b[2]'), ('a[0]', 'b[1]')])

    def test_constant_bits(self):
        text = "wire [1:0] a;\nassign a = 2'b10;"
        self.assertEqual(parse_aliases(text), [('a[1]', "1'b1"), ('a[0]', "1'b0")])

    def test_rejects_unsupported_assignments(self):
        for text in ['wire [1:0] a;\nwire b;\nassign a = b;',
                     'wire a;\nwire b;\nassign a = ~b;']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_aliases(text)

    def test_decimal_constant(self):
        text = "wire [31:0] a;\nassign a = 32'd536870912;"
        expected = [
            (f"a[{i}]", "1'b1" if i == 29 else "1'b0")
            for i in range(31, -1, -1)
        ]
        self.assertEqual(parse_aliases(text), expected)

if __name__ == '__main__':
    unittest.main()
