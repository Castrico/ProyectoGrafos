"""Tests for MinHeap, Cola and UnionFind (task A2). No pygame needed."""

import random
import unittest

from grafos.cola import Cola
from grafos.min_heap import MinHeap
from grafos.union_find import UnionFind


class TestMinHeap(unittest.TestCase):
    def test_pops_in_sorted_order(self):
        rng = random.Random(7)
        valores = [rng.randint(-50, 50) for _ in range(300)]
        heap = MinHeap()
        for v in valores:
            heap.push(v)
        self.assertEqual(len(heap), 300)
        self.assertEqual([heap.pop() for _ in range(300)], sorted(valores))
        self.assertTrue(heap.esta_vacio())

    def test_tuples_break_ties_by_second_field(self):
        heap = MinHeap()
        for item in [(2.0, "B"), (1.0, "Z"), (2.0, "A")]:
            heap.push(item)
        self.assertEqual(heap.pop(), (1.0, "Z"))
        self.assertEqual(heap.pop(), (2.0, "A"))
        self.assertEqual(heap.peek(), (2.0, "B"))

    def test_empty_heap_raises(self):
        with self.assertRaises(IndexError):
            MinHeap().pop()
        with self.assertRaises(IndexError):
            MinHeap().peek()


class TestCola(unittest.TestCase):
    def test_fifo_order(self):
        cola = Cola([1, 2])
        cola.encolar(3)
        self.assertEqual(cola.frente(), 1)
        self.assertEqual([cola.desencolar() for _ in range(3)], [1, 2, 3])
        self.assertTrue(cola.esta_vacia())

    def test_reuse_after_emptying(self):
        cola = Cola()
        cola.encolar("a")
        cola.desencolar()
        cola.encolar("b")
        self.assertEqual(list(cola), ["b"])
        with self.assertRaises(IndexError):
            Cola().desencolar()


class TestUnionFind(unittest.TestCase):
    def test_union_and_components(self):
        uf = UnionFind("ABCDE")
        self.assertEqual(uf.componentes, 5)
        self.assertTrue(uf.unir("A", "B"))
        self.assertTrue(uf.unir("C", "D"))
        self.assertFalse(uf.unir("B", "A"))
        self.assertTrue(uf.unir("B", "D"))
        self.assertTrue(uf.conectados("A", "C"))
        self.assertFalse(uf.conectados("A", "E"))
        self.assertEqual(uf.componentes, 2)


if __name__ == "__main__":
    unittest.main()
