# Expand and contract

1. Expand, first release: add the new column, copy the data and keep both columns equal with a trigger. The program uses only the new column. Down: drop the trigger and the new column.
2. Contract, a later release: drop the trigger and the old column. Down: add the old column again, fill it from the new one and restore the trigger.

- The trigger lets the previous version of the program run beside the new one in both releases.
- A column without a replacement: the first release stops using it and makes it nullable, the second drops it. The user approves the drop. The pull request says what down cannot restore.
