# Chapter 4 chunk plan

The notes are three lectures, one section each.

- `add_lesson/Chapters/chapter_4/4.1_cuts_and_connectivity.pdf` is Lecture 17, West §4.1.
- `add_lesson/Chapters/chapter_4/4.2_k-connected-graphs.pdf` is Lecture 18, West §4.2.
- `add_lesson/Chapters/chapter_4/4.3_network-flow.pdf` is Lecture 19, West §4.3.

Stored lessons: `lessons/chapter_04.json`. Lecture numbers on the question files are 17, 18, and 19. The Lecture 13 labels already used in Chapters 2 and 3 are left as they are.

Chapter 4 has 23 chunks. Section 4.1 is done before 4.2, and 4.2 before 4.3. A chunk is one step of one section, except that concept questions and identification each split into two chunks, as in the approved plan.

| Step | Chunks |
| --- | ---: |
| 1. Inventory | 3 |
| 2. Definitions | 3 |
| 3. Formulas | 3 |
| 4. Concept | 5 |
| 5. Identification | 6 |
| 6. Check | 3 |

1. Inventory for 4.1.
2. Definitions for 4.1: separating set, connectivity, deletion and cut-vertex, the three Harary constructions, disconnecting set, edge-connectivity, k-edge-connected, bracket, edge cut, 3-dipole, bond, block, and the four kinds of block.
3. Formulas for 4.1: the order bounds, complete and complete bipartite graphs, the cube, the degree bound, Harary degree and size, Harary connectivity, Whitney's inequality, the strict examples, cubic graphs, edges leaving a set, shore size, and the five blocks.
4. Concepts for 4.1, connectivity and Harary graphs.
5. Concepts for 4.1, edge cuts, bonds, and blocks.
6. Identification, easy and medium, for 4.1.
7. Identification, hard and extreme, for 4.1.
8. Check for 4.1.
9. Inventory for 4.2.
10. Definitions for 4.2, through fans. Ear decompositions use the corrected definition.
11. Formulas for 4.2. Example 18.18 is not one of them.
12. Concepts for 4.2, 2-connectivity, ears, and Robbins. The proved half of Remark 18.16 is included. Nash-Williams' converse is not.
13. Concepts for 4.2, Menger, the edge form, and fans. The digraph vertex form is not given its own "same proof" question.
14. Identification, easy and medium, for 4.2.
15. Identification, hard and extreme, for 4.2.
16. Check for 4.2.
17. Inventory for 4.3.
18. Definitions for 4.3, through contention.
19. Formulas for 4.3.
20. Concepts for 4.3.
21. Identification, easy and medium, for 4.3.
22. Identification, hard and extreme, for 4.3.
23. Check for 4.3.

The chapter test and the exam do not get their own files. They draw from these section folders.

## Counts

Every fact has one file at each of easy, medium, hard, and extreme. Formula facts follow the Chapter 2 and 3 pattern: a definition record, a symbolic formula with the same statement, and a numerical compute file, four difficulties each. The planning estimate of about 576 files counted one file per fact per difficulty and did not include that pairing. The bank that matches the existing schema has 836 question files: 308 in 4.1, 268 in 4.2, and 260 in 4.3.

Identification has six questions at each difficulty in each section. Answer keys were recomputed from the stored graphs.

## Directed and labeled graphs

Some 4.2 and 4.3 identification questions store arrows and edge labels. The fields are `directed`, `label`, `capacity`, and `flow` on an edge, plus `board`, `marked`, and `built` on the question. They are described in `quiz_mode/README.md`. The quiz player is not part of this chapter.

## Left out

Stated or cited results with no proof in these notes have no question files. Each inventory lists them. In particular: κ′(K₁) = 0, Nash-Williams' converse, the digraph vertex form of Menger asserted by "the same proof", the numerical claims of the reconstructed Example 18.18, the Edmonds–Karp bound, and the irrational non-terminating flow example.

The same skips as the approved plan: exercises, the starred items 4.1.20–4.1.24 and 4.2.24–4.2.26, Supplies and Demands 4.3.17–4.3.21, and the verification appendices.
