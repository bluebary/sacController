import asyncio


class GuacamoleInstruction:
    def __init__(self, opcode: str, *args: str) -> None:
        self.opcode = opcode
        self.args = list(args)

    def encode(self) -> str:
        parts = [self.opcode, *self.args]
        encoded = ",".join(f"{len(p)}.{p}" for p in parts)
        return encoded + ";"

    @classmethod
    def decode(cls, data: str) -> "GuacamoleInstruction":
        data = data.rstrip(";")
        parts: list[str] = []
        i = 0
        while i < len(data):
            dot = data.index(".", i)
            length = int(data[i:dot])
            value = data[dot + 1 : dot + 1 + length]
            parts.append(value)
            i = dot + 1 + length
            if i < len(data) and data[i] == ",":
                i += 1
        return cls(parts[0], *parts[1:])

    def __repr__(self) -> str:
        return f"GuacamoleInstruction({self.opcode!r}, {self.args!r})"


class GuacamoleClient:
    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None

    async def connect(self) -> None:
        self._reader, self._writer = await asyncio.open_connection(self.host, self.port)

    async def close(self) -> None:
        if self._writer:
            self._writer.close()
            await self._writer.wait_closed()
            self._writer = None
            self._reader = None

    async def send(self, instruction: GuacamoleInstruction) -> None:
        if not self._writer:
            raise RuntimeError("Not connected")
        self._writer.write(instruction.encode().encode("utf-8"))
        await self._writer.drain()

    async def receive(self) -> GuacamoleInstruction:
        if not self._reader:
            raise RuntimeError("Not connected")
        buf = bytearray()
        while True:
            byte = await self._reader.read(1)
            if not byte:
                raise ConnectionError("Connection closed by guacd")
            buf.extend(byte)
            if byte == b";":
                return GuacamoleInstruction.decode(buf.decode("utf-8"))

    async def handshake(
        self,
        protocol: str,
        params: dict[str, str],
    ) -> str:
        await self.send(GuacamoleInstruction("select", protocol))

        server_args_instruction = await self.receive()

        connect_args = [params.get(arg, "") for arg in server_args_instruction.args]
        await self.send(GuacamoleInstruction("connect", *connect_args))

        ready_instruction = await self.receive()
        if ready_instruction.opcode != "ready":
            raise ConnectionError(f"Expected 'ready', got {ready_instruction.opcode!r}")

        return ready_instruction.args[0]
