import React, { forwardRef, useActionState } from "react";
import { createRoot } from "react-dom/client";

const Input = forwardRef(function Input(props, ref) {
  return <input ref={ref} {...props} />;
});

function Form({ action }) {
  const [state, formAction] = useActionState(action, null);
  return (
    <form action={formAction}>
      <Input />
      {state}
    </form>
  );
}

const root = createRoot(document.getElementById("root"));
root.render(<Form action={() => "ok"} />);
