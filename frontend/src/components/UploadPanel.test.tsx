import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";

import { UploadPanel } from "./UploadPanel";

test("submits a selected file", async () => {
  const user = userEvent.setup();
  const onUpload = vi.fn().mockResolvedValue(undefined);

  render(<UploadPanel onUpload={onUpload} isPending={false} />);

  const input = screen.getByLabelText(/choose dataset/i);
  const file = new File(["order_id,country\n1,Indonesia"], "retail.csv", { type: "text/csv" });
  await user.upload(input, file);
  await user.click(screen.getByRole("button", { name: /upload and analyze/i }));

  expect(onUpload).toHaveBeenCalledWith(file);
});
