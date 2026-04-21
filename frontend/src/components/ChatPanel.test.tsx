import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";

import { ChatPanel } from "./ChatPanel";

test("sends a chat message", async () => {
  const user = userEvent.setup();
  const onSend = vi.fn().mockResolvedValue(undefined);

  render(<ChatPanel messages={[]} warnings={[]} isPending={false} onSend={onSend} />);

  await user.type(
    screen.getByPlaceholderText(/ask the agent to analyze/i),
    "buat chart top 10 country by revenue",
  );
  await user.click(screen.getByRole("button", { name: /send/i }));

  expect(onSend).toHaveBeenCalledWith("buat chart top 10 country by revenue");
});
