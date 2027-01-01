# Attendance Convergence Theory (ACT)

For the optional **offline exact-count calculator**, see [START-HERE.md](START-HERE.md) and the [fictional per-course event planner](EVENT-PLAN.md). These are planning arithmetic, not official attendance, leave or exam eligibility determinations. The local distribution name is `attendance-convergence-planner`; do not run generic `pip install attendance` (that name does not identify this project). See the reviewed offline wheel installation instructions before installing.

- [Architecture and implementation boundaries](ARCHITECTURE.md)
- [Measured installed CLI benchmark and reproducibility](BENCHMARK.md)

The **Attendance Convergence Theory (ACT)** describes a natural stabilization phenomenon in attendance behavior.  
When a student alternates consistently between attending and skipping classes — for example, attending one day and missing the next — their overall attendance percentage gradually converges to a **stable equilibrium** (typically **50%**).

This repository documents the theory, its mathematical formulation, and simple Python simulations demonstrating its behavior.

---

## 📘 Abstract
The *Attendance Convergence Theory* (ACT) proposes that when attendance alternates in a consistent ratio (like 1:1), the long-term attendance percentage stabilizes at a fixed point equal to the **attendance rate** \( r \), independent of initial attendance.

\[
\lim_{n \to \infty} P_n = r
\]
For alternating attendance (1:1), \( r = 0.5 \) or **50%**.

---

## 📂 Contents
attendance-convergence-theory/
│
├── README.md
├── ACT.md
├── stimulation.ipynb
├── LICENSE
└── images/

---

## 🧮 Mathematical Summary

Let  
- \( P_n \) = attendance percentage after \( n \) classes  
- \( r \) = attendance rate per cycle  

Then  
\[
P_{n+1} = P_n + \frac{r - P_n}{n+1}
\]
and  
\[
\lim_{n \to \infty} P_n = r
\]

---

## 🧠 Key Idea
- **Above 50%:** Attendance slowly decreases toward equilibrium.  
- **Below 50%:** Attendance slowly increases toward equilibrium.  
- **At 50%:** Attendance stabilizes.  

This creates a *self-correcting equilibrium*.

---

## 📊 Simulation
See [`stimulation.ipynb`](./stimulation.ipynb) for a simple Python-based demonstration of the convergence process.

---

## 🪪 License
Released under the **MIT License** — free for use with attribution.

---

## ✍️ Author
**[Noel Paul Tomy]**  
📅 November 2025  
🧩 Concept Originator of Attendance Convergence Theory (ACT)

