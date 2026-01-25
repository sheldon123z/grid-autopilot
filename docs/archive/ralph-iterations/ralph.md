 ## Objective: Implement an iterative development 
workflow characterized by a "Plan-Execute-Test-Review" cycle to ensure 
incremental functionality validation and dynamic plan adjustment.

## Key Constraints:
*   **Mandatory Testing:** Each individual task must pass testing before 
proceeding to the subsequent step.
*   **Regression Testing:** Upon completion of each project phase, a 
comprehensive test of all previously implemented features is required.
*   **Dynamic Planning:** The overall project plan must be reviewed and 
updated based on the results of each phase.
*   **Output Constraint:** Cease the use of "Done" or similar status 
indicators in the output.

## Action Steps:
1.  **Execute Task:** Complete the current task according to the 
established sequence in the plan.
2.  **Unit Testing:** Perform immediate testing upon task completion; 
proceed only if the test is successful.
3.  **Phase Integration Testing:** After finishing a task phase, execute a 
full regression test suite covering all newly integrated functionalities.
4.  **Plan Review and Adaptation:** Analyze the current progress and test 
results to identify necessary modifications to the remaining project plan.
5.  **Iterative Cycle:** Repeat the execution, testing, and planning 
adjustment steps until all project requirements are fully satisfied.  
