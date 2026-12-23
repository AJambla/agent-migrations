import React, { forwardRef, useActionState } from "react";
import { createRoot, hydrateRoot } from "react-dom/client";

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

class Search extends React.Component {
  input = React.createRef();

  componentDidMount() {
    this.input.current.focus();
  }

  render() {
    return <input type="search" ref={this.input} />;
  }
}

export function hydrateSearch(container) {
  const root = hydrateRoot(container, <Search />);
  return () => root.unmount();
}
