module github.com/andyhatestheworld/romanian-cnp-validator/scripts/cross-check/go

go 1.26

require github.com/andyhatestheworld/romanian-cnp-validator/packages/go v0.0.0

// Use the local source, not a published version.
replace github.com/andyhatestheworld/romanian-cnp-validator/packages/go => ../../../packages/go
