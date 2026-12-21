import React from "react";
import ReactDOM from "react-dom";
import { useFormState } from "react-dom";

function Form({ action }) {
  const [state, formAction] = useFormState(action, null);
  return (
    <form action={formAction}>
      <input ref="emailInput" />
      {state}
    </form>
  );
}

const rootEl = document.getElementById("root");
ReactDOM.render(<Form action={() => "ok"} />, rootEl);
