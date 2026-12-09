import { Component, type ErrorInfo, type ReactNode } from "react";
import { Alert } from "./Alert";
import { Button } from "./Button";

interface ErrorBoundaryProps {
  children: ReactNode;
  fallbackTitle?: string;
}

interface ErrorBoundaryState {
  hasError: boolean;
  errorMessage: string;
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = {
    hasError: false,
    errorMessage: "",
  };

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return {
      hasError: true,
      errorMessage: error.message || "Unexpected application error",
    };
  }

  componentDidCatch(_error: Error, _info: ErrorInfo): void {
    // Error state is surfaced cleanly in the UI without crashing the entire shell.
  }

  private handleReset = (): void => {
    this.setState({ hasError: false, errorMessage: "" });
  };

  render(): ReactNode {
    if (this.state.hasError) {
      return (
        <div role="alert" className="max-w-xl mx-auto my-8 space-y-4">
          <Alert tone="error">
            <div className="font-semibold">
              {this.props.fallbackTitle ?? "Something went wrong while rendering this view."}
            </div>
            <div className="text-xs opacity-90 mt-1">{this.state.errorMessage}</div>
          </Alert>
          <Button onClick={this.handleReset}>Retry View</Button>
        </div>
      );
    }
    return this.props.children;
  }
}
