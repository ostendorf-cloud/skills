# Tests of a check that runs a container engine

The check itself runs where an engine is. Its tests run without one, in the normal test task.

- Functions without side effects build the image reference and the engine commands. The engine is an argument.
- One test per supported engine asserts the exact image reference.
- An image that Compose or a build names without a registry: Podman stores it as `localhost/<name>:<tag>`, Docker as `<name>:<tag>`.
- A test asserts the arguments of the run command: image, published port, user, variables.
- A wait takes its request function, clock and sleep as arguments. Tests assert the exact URL it requests, the answer that ends it and that it gives up after the timeout.
- A program that stands in for the engine is needed only when the order of engine calls is what the test proves.
