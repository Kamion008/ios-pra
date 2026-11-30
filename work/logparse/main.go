package main

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"strings"

	unifiedlogs "github.com/Velocidex/go-macos-unifiedlogs"
)

func main() {
	if len(os.Args) < 2 {
		fmt.Fprintln(os.Stderr, "usage: uparse <logarchive-dir> [substring]")
		os.Exit(2)
	}
	base := os.Args[1]
	needle := ""
	if len(os.Args) > 2 {
		needle = strings.ToLower(os.Args[2])
	}

	provider := unifiedlogs.NewLogarchiveProvider(base)
	cache := unifiedlogs.NewMemoryStringCache()
	parser := unifiedlogs.NewUnifiedLogParser(provider, provider.Logger(), cache,
		unifiedlogs.ParserOptions{Threads: 1})

	events, err := parser.Parse(context.Background())
	if err != nil {
		fmt.Fprintln(os.Stderr, "parse:", err)
		os.Exit(1)
	}

	n := 0
	for l := range events {
		if needle != "" {
			hay := strings.ToLower(l.Message + " " + l.RawMessage + " " + l.Process + " " + l.Subsystem + " " + l.Category)
			if !strings.Contains(hay, needle) {
				continue
			}
		}
		b, err := json.Marshal(&l)
		if err != nil {
			continue
		}
		fmt.Println(string(b))
		n++
	}
	fmt.Fprintf(os.Stderr, "matched %d records\n", n)
}
