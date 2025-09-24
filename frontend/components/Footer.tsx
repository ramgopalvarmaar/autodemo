export function Footer() {
  return (
    <footer className="border-t">
      <div className="container mx-auto p-4 text-center text-sm text-muted-foreground">
        <p>&copy; {new Date().getFullYear()} Autodemo. All rights reserved.</p>
      </div>
    </footer>
  );
}
