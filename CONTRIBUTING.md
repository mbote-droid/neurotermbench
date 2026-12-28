# Adding a task

1. Copy the layout in README.md. Number the folder (`t04-...`) and never renumber it later.
2. Write the generator first. Every hidden case needs a known truth.
3. Write the reference solution, then the grader. Pool all cases before judging, so a good method does not fail by luck.
4. Write the planted-bug methods in `validation/` and at least one valid method that is not the reference. Valid ones must score 1, every bug 0. If a valid method fails, fix the grader or the design, not the method.
5. Write `instruction.md` last, short, in your own words. Say what the output is and the limits. Do not name the method.
6. `make lint layout test validate` must pass.
