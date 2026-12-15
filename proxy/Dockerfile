FROM golang:1.27.5-alpine AS builder

WORKDIR /src

COPY go.mod ./
COPY *.go ./

RUN CGO_ENABLED=0 GOOS=linux go build -o proxy .

FROM alpine:3.23

WORKDIR /app

COPY --from=builder /src/proxy .

EXPOSE 8080

CMD ["./proxy"]