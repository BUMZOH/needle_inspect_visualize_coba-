# Gitのユーザー名とメールアドレスの設定・運用方針

## 1. 目的

複数のWindows PCでGitとGitHubを利用する際、コミットを行ったPCを識別しながら、開発実績を自分のGitHubアカウントに集約するための設定方法を整理する。

## 2. Gitのユーザー情報とは

Gitではコミットを作成する際、作成者の名前とメールアドレスを履歴に記録する。

```bash
git config --global user.name "ユーザー名"
git config --global user.email "メールアドレス"
```

| 設定 | 役割 |
|---|---|
| `user.name` | コミット作成者の名前 |
| `user.email` | コミット作成者のメールアドレス |
| `--global` | 現在のOSユーザーが利用するGitの共通設定 |

これらはログイン情報ではなく、コミットに記録する情報である。通常はコミッター情報にも使用される。

## 3. ユーザー名はPCごとに変更してよい

`user.name` はGitHubのログイン名と一致させる必要がない。同一人物が複数のPCを使用する場合、PCごとに異なる名前を設定できる。

| PC | 設定例 |
|---|---|
| 自宅開発PC | Bunzo-Home |
| 会社開発PC | Bunzo-Office |
| 工場1のPC | Bunzo-Factory1 |
| 工場3のPC | Bunzo-Factory3 |

```bash
git config --global user.name "Bunzo-Factory1"
```

この方法により、Gitの履歴に記録された名前から作業したPCを判別しやすくなる。ただし、GitがPCを自動識別しているわけではない。また、GitHubの画面によっては関連付けられたアカウント名が表示されるため、確実に確認するには `git log` を利用する。

共用PCを複数人で使用する場合は、実際の作成者も識別できる名前やユーザー別設定を検討する。

## 4. メールアドレスはGitHub登録済みのものを使用する

```bash
git config --global user.email "your-email@example.com"
```

上記は例であり、実際には自分のGitHubアカウントに登録・確認済みのメールアドレスを指定する。

GitHubはコミットのメールアドレスを利用して、コミットをGitHubアカウントに関連付ける。ログインに使用するメールアドレスと必ずしも同一である必要はなく、同じアカウントに登録された別の確認済みアドレスでもよい。

全PCで同じメールアドレスを使用することで、PCごとに名前を変えても開発実績を一つのアカウントに集約できる。

## 5. Gitのユーザー情報とGitHub認証の違い

| 項目 | コミット情報 | GitHub認証 |
|---|---|---|
| 使用する情報 | user.name、user.email | アクセストークンなど |
| 主な処理 | git commit | 認証が必要なpush、pull、clone |
| 目的 | 作成者を履歴に記録 | リポジトリへのアクセス権を確認 |
| 管理方法 | Gitの設定 | Git Credential Managerなど |

```text
user.name / user.email           Git Credential Manager
          |                                |
          v                                v
      git commit                     git push / pull
          |                                |
          v                                v
  作成者情報を履歴に記録             GitHubへの接続認証
```

両者は独立した仕組みである。ユーザー情報を設定してもGitHubにログインしたことにはならない。また、GitHubにログインしても、ローカルのコミット作成者情報が必ず正しく設定されるとは限らない。

## 6. GitHub未登録のメールアドレスを使用した場合

Git自体はメールアドレスの実在確認を行わない。例えば `factory-pc1@example.invalid` でもコミットを作成できる。

| 機能 | 未登録アドレスの影響 |
|---|---|
| git add / commit | 原則なし |
| git push / pull / clone | 原則なし |
| GitHubへの認証 | なし |
| コミット履歴の保存 | なし |
| 自分のGitHubアカウントとの関連付け | できない |
| 自分のプロフィールへの開発実績の集計 | 原則されない |

企業のリポジトリなどでメールアドレスに関するルールが設定されている場合、pushが拒否される可能性もある。他人の実在するメールアドレスを使用してはいけない。

## 7. GitHubの「草」への影響

GitHubのプロフィールには、日ごとの開発活動を表示するコントリビューショングラフがある。緑色のマスが増えることを俗に「草が生える」という。

未登録のメールアドレスで作成したコミットは、通常、自分のアカウントのコミット実績として集計されない。毎日開発していても草が生えないという事態につながる。

登録済みアドレスを使用しても、すべてのコミットが無条件に集計されるわけではない。デフォルトブランチ（mainやmasterなど）への反映、フォークではないリポジトリなど、GitHubの集計条件を満たす必要がある。

プライベートリポジトリの活動も、プロフィールの設定で非公開の詳細を明かさずに表示できる。

## 8. メールアドレスを公開したくない場合

コミットに記録されたメールアドレスは履歴を閲覧できる人に確認される可能性がある。公開リポジトリでは特に注意する。

GitHubが発行する専用のnoreplyアドレスを使用すれば、実際のメールアドレスを公開せずにアカウントへの関連付けができる。

```text
12345678+username@users.noreply.github.com
```

これは形式の例である。実際のアドレスはGitHubのSettings → Emailsで確認し、そのままコピーする。

| 比較項目 | 登録済みアドレス | 未登録の架空アドレス | GitHub発行noreply |
|---|---|---|---|
| Gitの基本操作 | 可能 | 可能 | 可能 |
| アカウントとの関連付け | 可能 | 不可 | 可能 |
| 草の集計 | 条件を満たせば可能 | 原則不可 | 条件を満たせば可能 |
| 実際のメールアドレスの非公開 | 不可 | 可能 | 可能 |

## 9. 新しいPCでの設定手順

### 9.1 ユーザー情報の設定

```bash
git config --global user.name "Bunzo-Factory1"
git config --global user.email "your-email@example.com"
```

### 9.2 設定内容の確認

```bash
git config --global user.name
git config --global user.email
```

リポジトリ内で実際に適用される設定を確認する場合：

```bash
git config --show-origin --get user.name
git config --show-origin --get user.email
```

リポジトリ固有の設定がある場合、グローバル設定より優先されることがある。

### 9.3 コミット後の確認

```bash
git log -1 --format=fuller
```

Author欄の名前とメールアドレスを確認する。push後はGitHub上で自分のアカウントと関連付けられていることも確認する。

## 10. 既存PCの設定を変更する場合

同じ `git config --global` コマンドで変更できる。変更は今後作成するコミットに適用され、過去のコミットに記録された名前やメールアドレスは変更されない。

過去に使用した実在するメールアドレスを自分のGitHubアカウントに追加・確認することで、過去のコミットが関連付けられる場合もある。通常はこのためだけにコミット履歴を書き換える必要はない。

## 11. 今後の標準運用方針

| 設定項目 | 標準方針 |
|---|---|
| user.name | PCごとに異なる名前 |
| user.email | 全PCで共通のGitHub登録・確認済みアドレス（またはGitHub発行noreply） |
| GitHub認証 | Git Credential Manager |

**ユーザー名はPCの識別に使用し、メールアドレスはGitHubアカウントへの関連付けに使用する。**

この方針により、複数PCでの作業履歴の識別と、GitHubでの開発実績の集約を両立する。草もしっかり生やすことができる（集計条件を満たす場合）。

## 参考ページ

- [GitHubのメールアドレス設定](https://github.com/settings/emails)
- [GitHub Docs](https://docs.github.com/ja)
- [Git config公式マニュアル](https://git-scm.com/docs/git-config)
