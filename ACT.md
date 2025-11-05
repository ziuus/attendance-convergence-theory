# Attendance Convergence Theory (ACT)

## 1. Introduction
The Attendance Convergence Theory explains a natural stabilization behavior in attendance percentages over time.  
If a person alternates between attending and skipping in a consistent ratio (e.g., 1:1), their attendance converges toward a fixed equilibrium value — commonly 50%.

---

## 2. Mathematical Model
Let  
- \( T \) = total number of classes  
- \( A \) = attended classes  
- \( P = \frac{A}{T} \times 100 \) = attendance percentage  
- \( r = \frac{a}{a + b} \) = attendance rate per cycle,  
  where \( a \) = attended days, \( b \) = missed days.

Then the recursive model:
\[
P_{n+1} = P_n + \frac{r - P_n}{n+1}
\]
gives the convergence:
\[
\lim_{n \to \infty} P_n = r
\]

---

## 3. Equilibrium Examples
| Attendance Pattern | Ratio (a:b) | Convergence (r) |
|--------------------|-------------|-----------------|
| 1 Attend : 1 Skip  | 1:1 | 50% |
| 2 Attend : 1 Skip  | 2:1 | 66.6% |
| 3 Attend : 2 Skip  | 3:2 | 60% |

---

## 4. Graphical Behavior
The attendance curve follows a **damped oscillation**, stabilizing over time toward its equilibrium rate.

---

## 5. Applications
- Predicting long-term attendance trends  
- Modeling consistency behavior  
- Simulating equilibrium in binary choice systems  
- Educational data analytics

---

## 6. Conclusion
Regardless of the starting point, attendance under consistent alternating patterns stabilizes at a fixed percentage determined by the attendance ratio.  
This represents a simple yet universal convergence phenomenon applicable to participation modeling and behavioral analytics.

---

**Author:** [Noel Paul Tomy]  
**Date:** November 2025  
**License:** MIT  

