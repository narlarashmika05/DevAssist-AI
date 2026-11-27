# Operating Systems Reference Notes

## What an operating system does
An operating system manages hardware and provides services to programs: process management, memory management, file systems, device I/O, security and the user interface. The kernel runs in privileged kernel mode; applications run in user mode and request services through system calls (open, read, write, fork, exec).

## Process vs thread
A process is a program in execution with its own address space, open files and resources, described by a Process Control Block (PCB). A thread is a lightweight unit of execution inside a process; threads share the process's memory and files but each has its own stack, registers and program counter. Thread creation and context switches are cheaper than for processes, but shared memory requires synchronisation.

## Process states
New, Ready, Running, Waiting (blocked on I/O or an event) and Terminated. A context switch saves the state of the running process in its PCB and loads another's; it is pure overhead.

## CPU scheduling
Criteria: CPU utilisation, throughput, turnaround time, waiting time, response time.
- FCFS (first come, first served): simple, suffers from the convoy effect.
- SJF (shortest job first): optimal average waiting time but needs burst prediction and can starve long jobs; SRTF is its preemptive version.
- Priority scheduling: may starve low-priority processes; aging fixes starvation.
- Round Robin: each process gets a time quantum; good response time; too small a quantum causes many context switches.
- Multilevel feedback queues move processes between queues based on behaviour.

## Synchronisation
A race condition occurs when the result depends on the timing of concurrent access to shared data. The critical section problem requires mutual exclusion, progress and bounded waiting. Tools: mutex locks (one owner), semaphores (counting: wait/P decrements, signal/V increments; binary semaphores act like locks), monitors and condition variables. Classic problems: producer-consumer (bounded buffer), readers-writers and dining philosophers.

## Deadlock
Deadlock needs all four Coffman conditions: mutual exclusion, hold and wait, no preemption and circular wait. Handling strategies: prevention (break one condition, e.g. impose a global lock ordering to prevent circular wait), avoidance (Banker's algorithm keeps the system in a safe state), detection and recovery (resource allocation graph / wait-for graph, then kill or roll back a process), or ignoring it (ostrich algorithm). Starvation is different: a process waits indefinitely while others progress.

## Memory management
Logical (virtual) addresses are translated to physical addresses by the MMU. Contiguous allocation suffers from external fragmentation. Paging splits memory into fixed-size frames and processes into pages, eliminating external fragmentation (some internal fragmentation remains); a page table maps pages to frames, and the TLB caches recent translations. Segmentation divides memory into variable-size logical segments (code, stack, heap).

## Virtual memory and page replacement
Virtual memory lets a process use more memory than physically available by keeping only needed pages in RAM (demand paging). A page fault occurs when a referenced page is not in memory and must be loaded from disk. Replacement algorithms: FIFO (suffers Belady's anomaly: more frames can cause more faults), Optimal (replace the page used furthest in the future; theoretical benchmark), LRU (least recently used; good approximation), and Clock/second-chance. Thrashing happens when processes spend more time paging than executing because their working sets do not fit in memory.

## File systems and disk scheduling
File allocation methods: contiguous, linked and indexed (inodes in Unix). Directories map names to files. Disk scheduling algorithms: FCFS, SSTF (shortest seek time first), SCAN (elevator), C-SCAN and LOOK.

## Inter-process communication
IPC mechanisms: pipes, message queues, shared memory (fastest, needs synchronisation), sockets and signals.

## Fork and exec
`fork()` creates a child process that is a copy of the parent (copy-on-write); it returns 0 in the child and the child's PID in the parent. `exec()` replaces the current process image with a new program. A zombie process has finished but its parent has not called `wait()`; an orphan process has lost its parent and is adopted by init/systemd.
